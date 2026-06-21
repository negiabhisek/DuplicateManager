import os
import sqlite3
from pathlib import Path
import pytest

from duplicatemanager.core.filesystem import build_file_identity, canonicalize_path
from duplicatemanager.core.scanner import scan_directory, ScanError
from duplicatemanager.core.indexer import ExactIndexer
from duplicatemanager.core.exact_duplicates import ExactGroupingEngine, validate_action_batch
from duplicatemanager.core.cli import run_cli, parse_args
from duplicatemanager.persistence import (
    initialize_database,
    create_scan_session,
    complete_scan_session,
    upsert_file_record,
    mark_unseen_files_missing,
)


@pytest.fixture
def test_db(tmp_path):
    db_path = tmp_path / "test_duplicate_manager.db"
    initialize_database(db_path)
    return db_path


def test_cache_reuse_and_invalidation(tmp_path, test_db):
    # Setup test file
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    file_path = scan_root / "test.jpg"
    file_path.write_bytes(b"some image data here")

    # Double of size to allow size collision
    file_path_dup = scan_root / "test_dup.jpg"
    file_path_dup.write_bytes(b"some image data here")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        # 1. Run first scan and index
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        indexer = ExactIndexer(conn)
        indexed_count = indexer.index()
        assert indexed_count == 2

        # Verify hashes are stored
        hashes = conn.execute("SELECT * FROM hashes").fetchall()
        assert len(hashes) == 2
        assert hashes[0]["full_hash"] is not None

        # 2. Re-run scan without changing the file on disk. Verify cache is reused (not rehashed).
        session_id_2 = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id_2)
        complete_scan_session(conn, session_id_2)
        
        indexed_count_2 = indexer.index()
        # No files should be hashed again since sizes and mtimes did not change
        assert indexed_count_2 == 0

        # 3. Modify one file (keep size same but change content)
        import time
        file_path.write_bytes(b"some other data here")
        past_time = time.time() - 10
        os.utime(file_path, (past_time, past_time))
        
        session_id_3 = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id_3)
        complete_scan_session(conn, session_id_3)
        
        # Since the size is same but mtime is updated, upsert_file_record should invalidate the hash
        # and delete it from the hashes table.
        # Now indexer should rehash that file.
        indexed_count_3 = indexer.index()
        assert indexed_count_3 >= 1


def test_mtime_skew_tolerance(tmp_path, test_db):
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    file_path = scan_root / "test.jpg"
    file_path.write_bytes(b"content")
    
    file_path_dup = scan_root / "test_dup.jpg"
    file_path_dup.write_bytes(b"content")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        # Scan and hash
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        indexer = ExactIndexer(conn)
        indexer.index()

        hashes_before = conn.execute("SELECT * FROM hashes").fetchall()
        assert len(hashes_before) == 2
        
        # Fetch file record to simulate mtime update with 1-second skew
        file_row = conn.execute(
            "SELECT * FROM files WHERE canonical_path = ?",
            (canonicalize_path(file_path),)
        ).fetchone()
        
        # Get scan items to obtain matching device/inode values
        items = list(scan_directory(scan_root))
        item_to_skew = [item for item in items if "test.jpg" in item.canonical_path][0]
        
        # Recreate object with skewed mtime
        skewed_mtime_ns = file_row["mtime_ns"] + 1_000_000_000
        from duplicatemanager.core.filesystem import FileIdentity
        identity_skewed = FileIdentity(
            canonical_path=item_to_skew.canonical_path,
            display_path=item_to_skew.display_path,
            volume_id=item_to_skew.volume_id,
            size_bytes=item_to_skew.size_bytes,
            mtime_ns=skewed_mtime_ns,
            ctime_ns=item_to_skew.ctime_ns,
            device_id=item_to_skew.device_id,
            file_id=item_to_skew.file_id,
        )

        session_id_2 = create_scan_session(conn)
        # This upsert should NOT invalidate the hash because the mtime skew is <= 2 seconds
        upsert_file_record(conn, identity_skewed, session_id_2)
        complete_scan_session(conn, session_id_2)

        # Hash records should still exist
        hashes_after = conn.execute("SELECT * FROM hashes").fetchall()
        assert len(hashes_after) == 2
        
        # Indexer should hash nothing
        assert indexer.index() == 0


def test_hard_link_safety_and_cross_volume_behavior(tmp_path, test_db):
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    # Create file
    file_a = scan_root / "file_a.jpg"
    file_a.write_bytes(b"shared duplicate bytes")
    
    # Create a hard link on the same volume
    file_b = scan_root / "file_b.jpg"
    try:
        os.link(file_a, file_b)
    except OSError:
        pytest.skip("Hard links not supported on this volume or permission denied")

    # Create an independent file with the same content (a true duplicate)
    file_c = scan_root / "file_c.jpg"
    file_c.write_bytes(b"shared duplicate bytes")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        # Scan and index
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        indexer = ExactIndexer(conn)
        indexer.index()

        # Group exact duplicates
        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()

        # Assert groups
        assert len(groups) == 1
        group = groups[0]
        
        # It should recognize that file_a and file_b are same-volume hard links,
        # grouping them into 1 physical file container.
        # file_c is a separate physical file.
        # Thus, there should be exactly 2 physical file groups.
        assert len(group.physical_files) == 2
        
        # Verify sizes and hash
        assert group.size_bytes == len(b"shared duplicate bytes")
        
        # Find which physical file group has the hard links
        hardlink_group = None
        single_file_group = None
        for pg in group.physical_files:
            if len(pg.files) == 2:
                hardlink_group = pg
            elif len(pg.files) == 1:
                single_file_group = pg
                
        assert hardlink_group is not None
        assert single_file_group is not None
        
        paths = {f.canonical_path for f in hardlink_group.files}
        assert canonicalize_path(file_a) in paths
        assert canonicalize_path(file_b) in paths
        assert single_file_group.files[0].canonical_path == canonicalize_path(file_c)


def test_renamed_duplicates(tmp_path, test_db):
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    # Two files with different names but same content
    file_a = scan_root / "image.jpg"
    file_a.write_bytes(b"original image content")
    file_b = scan_root / "renamed_copy.jpg"
    file_b.write_bytes(b"original image content")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        indexer = ExactIndexer(conn)
        indexer.index()

        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()

        assert len(groups) == 1
        group = groups[0]
        assert len(group.physical_files) == 2
        paths = {f.canonical_path for f in group.all_files}
        assert canonicalize_path(file_a) in paths
        assert canonicalize_path(file_b) in paths


def test_normal_folder_scan_integration(tmp_path, test_db):
    # Test normal scan CLI configuration
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    
    file_a = dir_a / "dup1.txt"
    file_a.write_bytes(b"duplicate txt")
    file_b = dir_a / "dup2.txt"
    file_b.write_bytes(b"duplicate txt")
    
    # Run CLI
    args = parse_args([str(dir_a), "--db", str(test_db)])
    status = run_cli(args)
    assert status == 0

    # Query groups from SQLite
    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()
        assert len(groups) == 1
        assert "normal" in groups[0].relationships


def test_curated_cross_group_duplicates(tmp_path, test_db):
    src_dir = tmp_path / "source_folder"
    src_dir.mkdir()
    dest_dir = tmp_path / "dest_folder"
    dest_dir.mkdir()

    # Source file
    file_src = src_dir / "photo.jpg"
    file_src.write_bytes(b"curated photo data")

    # Destination copy (source -> destination duplicate)
    file_dest = dest_dir / "photo_copy.jpg"
    file_dest.write_bytes(b"curated photo data")

    # Destination -> Destination duplicate
    file_dest_dup = dest_dir / "photo_copy_2.jpg"
    file_dest_dup.write_bytes(b"curated photo data")

    # Run CLI with source/destination roles
    args = parse_args([
        "--source", str(src_dir),
        "--destination", str(dest_dir),
        "--db", str(test_db)
    ])
    status = run_cli(args)
    assert status == 0

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()

        assert len(groups) == 1
        group = groups[0]
        # Should flag source-destination relationship since copies exist in both
        # And destination-destination since 2 copies exist in dest_folder
        assert "source-destination" in group.relationships
        assert "destination-destination" in group.relationships


def test_interrupted_scan_resume_behavior(tmp_path, test_db):
    scan_root = tmp_path / "resume_scan"
    scan_root.mkdir()
    
    # Create 3 duplicate files
    file_1 = scan_root / "f1.bin"
    file_1.write_bytes(b"common content")
    file_2 = scan_root / "f2.bin"
    file_2.write_bytes(b"common content")
    file_3 = scan_root / "f3.bin"
    file_3.write_bytes(b"common content")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        # 1. First scan session
        session_id = create_scan_session(conn)
        
        # Simulate scanning only f1.bin and f2.bin, and then it is interrupted
        for item in scan_directory(scan_root):
            if "f3.bin" not in item.canonical_path:
                upsert_file_record(conn, item, session_id)
        
        # We do not complete the session cleanly or run the indexer

        # 2. Resume session
        session_id_2 = create_scan_session(conn)
        
        # Scan again - it discovers all three files
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id_2)
            
        complete_scan_session(conn, session_id_2)
        
        # Run Indexer
        indexer = ExactIndexer(conn)
        indexed_count = indexer.index()
        assert indexed_count == 3  # Hashed all 3 files
        
        # Run Grouping
        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()
        assert len(groups) == 1
        assert len(groups[0].all_files) == 3


def test_action_validation(tmp_path, test_db):
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    file_a = scan_root / "a.bin"
    file_a.write_bytes(b"abc")
    file_b = scan_root / "b.bin"
    file_b.write_bytes(b"abc")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        indexer = ExactIndexer(conn)
        indexer.index()
        
        engine = ExactGroupingEngine(conn)
        groups = engine.get_duplicate_groups()
        group = groups[0]

        canon_a = canonicalize_path(file_a)
        canon_b = canonicalize_path(file_b)

        # Deleting only a.bin leaves b.bin as keeper -> VALID
        assert validate_action_batch(group, {canon_a}) is True

        # Deleting both a.bin and b.bin leaves zero keepers -> INVALID
        assert validate_action_batch(group, {canon_a, canon_b}) is False


def test_exact_indexer_concurrency_and_chunking(tmp_path, test_db):
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir()
    
    # Create 4 duplicate files
    for i in range(4):
        f = scan_root / f"file_{i}.bin"
        f.write_bytes(b"concurrency content")

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row
        
        session_id = create_scan_session(conn)
        for item in scan_directory(scan_root):
            upsert_file_record(conn, item, session_id)
        complete_scan_session(conn, session_id)
        
        # Test indexer with multiple workers and throttle delay
        indexer = ExactIndexer(conn, batch_size=2, worker_count=3, throttle_delay=0.05)
        indexed_count = indexer.index()
        assert indexed_count == 4

        # Verify hashes are stored
        hashes = conn.execute("SELECT * FROM hashes").fetchall()
        assert len(hashes) == 4
        assert hashes[0]["full_hash"] is not None

