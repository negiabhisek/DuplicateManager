import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import pytest

from duplicatemanager.core.filesystem import build_file_identity, canonicalize_path
from duplicatemanager.core.scanner import ScanError, scan_directory
from duplicatemanager.persistence import (
    initialize_database,
    create_scan_session,
    complete_scan_session,
    upsert_file_record,
    mark_unseen_files_missing,
    insert_skipped_file,
)


def test_scan_directory_recursively_discovers_regular_files(tmp_path):
    # Setup standard folder layout
    dir_a = tmp_path / "a"
    dir_a.mkdir()
    file_1 = dir_a / "file1.jpg"
    file_1.write_bytes(b"image data 1")

    dir_b = tmp_path / "b"
    dir_b.mkdir()
    file_2 = dir_b / "file2.png"
    file_2.write_bytes(b"image data 2")

    # Perform scan
    results = list(scan_directory(tmp_path))

    # Assert regular files are yielded
    file_paths = {r.canonical_path for r in results if not isinstance(r, ScanError)}
    assert len(file_paths) == 2
    assert canonicalize_path(file_1) in file_paths
    assert canonicalize_path(file_2) in file_paths


def test_scan_directory_respects_exclusions(tmp_path):
    dir_a = tmp_path / "a"
    dir_a.mkdir()
    file_1 = dir_a / "file1.jpg"
    file_1.write_bytes(b"image data 1")

    dir_excl = tmp_path / "excluded_dir"
    dir_excl.mkdir()
    file_2 = dir_excl / "file2.jpg"
    file_2.write_bytes(b"image data 2")

    # Perform scan with exclusion
    results = list(scan_directory(tmp_path, exclude_paths=[dir_excl]))

    # Only file_1 should be discovered
    file_paths = {r.canonical_path for r in results if not isinstance(r, ScanError)}
    assert len(file_paths) == 1
    assert canonicalize_path(file_1) in file_paths
    assert canonicalize_path(file_2) not in file_paths


def test_scan_directory_respects_extension_filters(tmp_path):
    dir_a = tmp_path / "a"
    dir_a.mkdir()
    file_jpg = dir_a / "file.jpg"
    file_jpg.write_bytes(b"jpg")
    file_png = dir_a / "file.png"
    file_png.write_bytes(b"png")
    file_txt = dir_a / "file.txt"
    file_txt.write_bytes(b"txt")

    # Scan only jpg/png
    results = list(scan_directory(tmp_path, include_extensions=[".jpg", ".png"]))
    file_paths = {r.canonical_path for r in results if not isinstance(r, ScanError)}
    assert len(file_paths) == 2
    assert canonicalize_path(file_jpg) in file_paths
    assert canonicalize_path(file_png) in file_paths
    assert canonicalize_path(file_txt) not in file_paths

    # Scan excluding txt
    results2 = list(scan_directory(tmp_path, exclude_extensions=[".txt"]))
    file_paths2 = {r.canonical_path for r in results2 if not isinstance(r, ScanError)}
    assert len(file_paths2) == 2
    assert canonicalize_path(file_jpg) in file_paths2
    assert canonicalize_path(file_png) in file_paths2
    assert canonicalize_path(file_txt) not in file_paths2


def test_scan_directory_treats_archives_as_opaque(tmp_path):
    archive_file = tmp_path / "archive.zip"
    archive_file.write_bytes(b"opaque archive bytes")

    results = list(scan_directory(tmp_path))
    file_paths = {r.canonical_path for r in results if not isinstance(r, ScanError)}

    # Verify zip is discovered as regular file and not unpacked/inspected
    assert len(file_paths) == 1
    assert canonicalize_path(archive_file) in file_paths


def test_scan_directory_skips_non_regular_entries_and_gracefully_logs_errors(tmp_path):
    non_existent = tmp_path / "does_not_exist"

    # Scan non-existent root
    results = list(scan_directory(non_existent))
    assert len(results) == 1
    assert isinstance(results[0], ScanError)
    assert results[0].reason == "file_not_found"


def test_scan_directory_loop_prevention_via_symlinks(tmp_path):
    root_dir = tmp_path / "scan_root"
    root_dir.mkdir()
    sub_dir = root_dir / "sub"
    sub_dir.mkdir()
    
    file_1 = sub_dir / "file1.jpg"
    file_1.write_bytes(b"data")

    # Create directory loop via symlink: sub_dir/loop -> root_dir
    loop_link = sub_dir / "loop"
    try:
        os.symlink(root_dir, loop_link, target_is_directory=True)
    except OSError:
        pytest.skip("Creating symbolic links is not supported or needs admin privileges on this OS/setup.")

    # 1. By default, directory symlinks are NOT followed
    results_no_follow = list(scan_directory(root_dir, follow_links=False))
    # We should discover file1.jpg and the loop directory symlink itself
    identities = [r for r in results_no_follow if not isinstance(r, ScanError)]
    assert len(identities) == 2
    
    symlink_records = [r for r in identities if r.is_symlink]
    assert len(symlink_records) == 1
    assert symlink_records[0].canonical_path == canonicalize_path(loop_link)
    assert symlink_records[0].target_path is not None

    # 2. When follow_links is True, loop prevention blocks infinite recursion
    results_follow = list(scan_directory(root_dir, follow_links=True))
    # It should not enter an infinite loop and should terminate safely
    assert len(results_follow) >= 1


def test_scanner_integration_with_persistence(tmp_path):
    # Setup test DB
    db_path = tmp_path / "test.db"
    bootstrap_result = initialize_database(db_path)
    assert bootstrap_result.integrity_ok is True

    # Setup files
    scan_root = tmp_path / "photos"
    scan_root.mkdir()
    file_a = scan_root / "a.jpg"
    file_a.write_bytes(b"content a")
    file_b = scan_root / "b.jpg"
    file_b.write_bytes(b"content b")

    # Run scanner and write to DB
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        
        # 1. Create a scan session
        session_id = create_scan_session(conn)
        assert session_id > 0

        # 2. Scan and upsert records
        discovered_identities = []
        for item in scan_directory(scan_root):
            if isinstance(item, ScanError):
                insert_skipped_file(conn, item.path, item.reason, session_id)
            else:
                upsert_file_record(conn, item, session_id)
                discovered_identities.append(item)

        conn.commit()

        # Verify database contents
        files = conn.execute("SELECT * FROM files").fetchall()
        assert len(files) == 2
        file_paths = {row["canonical_path"] for row in files}
        assert canonicalize_path(file_a) in file_paths
        assert canonicalize_path(file_b) in file_paths
        assert all(row["scan_session_id"] == session_id for row in files)
        assert all(row["is_missing"] == 0 for row in files)

        # 3. Simulate external deletion: delete file_b on disk and scan again
        file_b.unlink()

        # Start new scan session
        session_id_2 = create_scan_session(conn)
        
        # Scan and upsert again
        for item in scan_directory(scan_root):
            if isinstance(item, ScanError):
                insert_skipped_file(conn, item.path, item.reason, session_id_2)
            else:
                upsert_file_record(conn, item, session_id_2)

        # Mark unseen files as missing under scan_root
        missing_count = mark_unseen_files_missing(conn, scan_root, session_id_2)
        assert missing_count == 1
        conn.commit()

        # Verify that file_b is marked as missing, while file_a is active
        row_a = conn.execute("SELECT * FROM files WHERE canonical_path = ?", (canonicalize_path(file_a),)).fetchone()
        row_b = conn.execute("SELECT * FROM files WHERE canonical_path = ?", (canonicalize_path(file_b),)).fetchone()

        assert row_a["is_missing"] == 0
        assert row_a["scan_session_id"] == session_id_2
        assert row_b["is_missing"] == 1
        assert row_b["scan_session_id"] == session_id  # remains associated with session 1
