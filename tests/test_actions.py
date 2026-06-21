import os
import shutil
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from duplicatemanager.core.exact_duplicates import ExactGroupingEngine, ExactDuplicateFile, PhysicalFileGroup, ExactDuplicateGroup
from duplicatemanager.core.actions import ActionManager, ActionValidationError
from duplicatemanager.persistence import initialize_database, add_folder_config, upsert_file_record
from duplicatemanager.core.filesystem import build_file_identity, canonicalize_path


@pytest.fixture
def test_env(tmp_path):
    """Fixture establishing a test DB and directory structure."""
    db_path = tmp_path / "test_actions.db"
    bootstrap = initialize_database(db_path)
    assert bootstrap.integrity_ok

    # Scanned source/destination directories
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir()

    # Backup root
    backup_root = tmp_path / "backup"
    backup_root.mkdir()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Register folders in DB
    add_folder_config(conn, str(src_dir), role="source", is_protected=True, priority=10)
    add_folder_config(conn, str(dest_dir), role="destination", is_protected=False, priority=5)

    return {
        "conn": conn,
        "src_dir": src_dir,
        "dest_dir": dest_dir,
        "backup_root": backup_root,
        "db_path": db_path,
        "tmp_path": tmp_path,
    }


def test_action_preflight_checks(test_env):
    conn = test_env["conn"]
    src_dir = test_env["src_dir"]
    dest_dir = test_env["dest_dir"]
    backup_root = test_env["backup_root"]

    # Create duplicate files on disk
    f1_path = src_dir / "pic.jpg"
    f2_path = dest_dir / "pic_copy.jpg"
    f1_path.write_bytes(b"data1")
    f2_path.write_bytes(b"data1")

    # Add to DB
    f1_id = build_file_identity(f1_path)
    f2_id = build_file_identity(f2_path)
    
    file_id1 = upsert_file_record(conn, f1_id, 1)
    file_id2 = upsert_file_record(conn, f2_id, 1)

    # Insert hashes
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id1, "hash1"))
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id2, "hash1"))
    conn.commit()

    manager = ActionManager(conn)

    # Test Validation: File Missing from Index
    with pytest.raises(ActionValidationError, match="File not found in index"):
        manager.validate_action_batch([{"path": "nonexistent.jpg", "action_type": "delete"}])

    # Test Validation: File Missing on Disk
    # Create indexed file and delete from disk
    f3_path = dest_dir / "temp.jpg"
    f3_path.write_bytes(b"data")
    f3_id = build_file_identity(f3_path)
    file_id3 = upsert_file_record(conn, f3_id, 1)
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id3, "hash2"))
    conn.commit()
    f3_path.unlink()

    with pytest.raises(ActionValidationError, match="File missing on disk"):
        manager.validate_action_batch([{"path": str(f3_path), "action_type": "delete"}])

    # Test Validation: Protected folder delete block
    with pytest.raises(ActionValidationError, match="Cannot delete/trash file from protected folder"):
        manager.validate_action_batch([{"path": str(f1_path), "action_type": "delete"}])

    # Test Validation: Keeper Invariant (cannot delete all files in a group)
    # Both files deleted -> leaves group with 0 keepers
    with pytest.raises(ActionValidationError, match="Action would leave duplicate group with zero keepers"):
        # We override protection to focus purely on the keeper check
        manager.validate_action_batch(
            [
                {"path": str(f1_path), "action_type": "delete"},
                {"path": str(f2_path), "action_type": "delete"},
            ],
            allow_protected_deletion=True,
        )


def test_backup_action_and_undo(test_env):
    conn = test_env["conn"]
    src_dir = test_env["src_dir"]
    dest_dir = test_env["dest_dir"]
    backup_root = test_env["backup_root"]

    f1_path = src_dir / "sub" / "photo.jpg"
    f2_path = dest_dir / "sub" / "photo_dup.jpg"
    f1_path.parent.mkdir(parents=True, exist_ok=True)
    f2_path.parent.mkdir(parents=True, exist_ok=True)
    f1_path.write_bytes(b"imagedata")
    f2_path.write_bytes(b"imagedata")

    file_id1 = upsert_file_record(conn, build_file_identity(f1_path), 1)
    file_id2 = upsert_file_record(conn, build_file_identity(f2_path), 1)

    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id1, "hash2"))
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id2, "hash2"))
    conn.commit()

    manager = ActionManager(conn)

    # Let's perform a backup action on f2 (destination copy)
    actions = [{"path": str(f2_path), "action_type": "backup"}]
    action_id = manager.execute_action_batch(actions, backup_root=str(backup_root))

    # Verify backup execution on disk
    expected_backup_path = backup_root / "sub" / "photo_dup.jpg"
    assert expected_backup_path.exists()
    assert not f2_path.exists()

    # Verify DB records
    action_row = conn.execute("SELECT status, action_type FROM actions WHERE id = ?", (action_id,)).fetchone()
    assert action_row["status"] == "completed"
    assert action_row["action_type"] == "backup"

    item_row = conn.execute("SELECT status, backup_path FROM action_items WHERE action_id = ?", (action_id,)).fetchone()
    assert item_row["status"] == "completed"
    assert Path(item_row["backup_path"]) == expected_backup_path

    # Verify is_missing set in DB
    file_row = conn.execute("SELECT is_missing FROM files WHERE id = ?", (file_id2,)).fetchone()
    assert file_row["is_missing"] == 1

    # Now Undo!
    undo_results = manager.undo_backup_action(action_id)
    assert undo_results[canonicalize_path(f2_path)] == "undone"

    # Verify files restored on disk
    assert f2_path.exists()
    assert not expected_backup_path.exists()

    # Verify DB marked as active
    file_row = conn.execute("SELECT is_missing FROM files WHERE id = ?", (file_id2,)).fetchone()
    assert file_row["is_missing"] == 0

    # Verify action item status marked undone
    item_row = conn.execute("SELECT status FROM action_items WHERE action_id = ?", (action_id,)).fetchone()
    assert item_row["status"] == "undone"


@patch("duplicatemanager.core.actions.send2trash")
def test_trash_and_delete_actions(mock_send2trash, test_env):
    conn = test_env["conn"]
    src_dir = test_env["src_dir"]
    dest_dir = test_env["dest_dir"]

    f1_path = src_dir / "photo.jpg"
    f2_path = dest_dir / "photo_dup.jpg"
    f1_path.write_bytes(b"data")
    f2_path.write_bytes(b"data")

    file_id1 = upsert_file_record(conn, build_file_identity(f1_path), 1)
    file_id2 = upsert_file_record(conn, build_file_identity(f2_path), 1)

    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id1, "hash3"))
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id2, "hash3"))
    conn.commit()

    manager = ActionManager(conn)

    # Trash f2 (unprotected destination copy)
    actions_trash = [{"path": str(f2_path), "action_type": "trash"}]
    action_id_trash = manager.execute_action_batch(actions_trash)
    
    mock_send2trash.assert_called_once_with(canonicalize_path(f2_path))

    # Delete f2 (delete path)
    # Restore file on disk (since mock_send2trash didn't physically delete it)
    f2_path.write_bytes(b"data")
    # Reset files DB status for f2 to not missing
    conn.execute("UPDATE files SET is_missing = 0 WHERE id = ?", (file_id2,))
    conn.commit()

    actions_delete = [{"path": str(f2_path), "action_type": "delete"}]
    action_id_delete = manager.execute_action_batch(actions_delete)

    assert not f2_path.exists()


def test_backup_failure_stops_group_processing(test_env):
    conn = test_env["conn"]
    src_dir = test_env["src_dir"]
    dest_dir = test_env["dest_dir"]
    backup_root = test_env["backup_root"]

    f1_path = src_dir / "photo.jpg"
    f2_path = dest_dir / "photo_dup.jpg"
    f3_path = dest_dir / "photo_dup2.jpg"
    f1_path.write_bytes(b"data")
    f2_path.write_bytes(b"data")
    f3_path.write_bytes(b"data")

    file_id1 = upsert_file_record(conn, build_file_identity(f1_path), 1)
    file_id2 = upsert_file_record(conn, build_file_identity(f2_path), 1)
    file_id3 = upsert_file_record(conn, build_file_identity(f3_path), 1)

    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id1, "hash4"))
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id2, "hash4"))
    conn.execute("INSERT INTO hashes (file_id, full_hash) VALUES (?, ?)", (file_id3, "hash4"))
    conn.commit()

    manager = ActionManager(conn)

    # Let's mock shutil.move to fail on f2
    def mock_move(src, dst):
        if "photo_dup.jpg" in src:
            raise PermissionError("Access denied")
        shutil.copy2(src, dst)
        os.remove(src)

    actions = [
        {"path": str(f2_path), "action_type": "backup"},
        {"path": str(f3_path), "action_type": "backup"},
    ]

    with patch("shutil.move", side_effect=mock_move):
        action_id = manager.execute_action_batch(actions, backup_root=str(backup_root))

    # Verify that f2 failed, and f3 was not processed (it was cancelled due to prior failure in group)
    f2_status = conn.execute("SELECT status, error_message FROM action_items WHERE original_path = ?", (canonicalize_path(f2_path),)).fetchone()
    assert f2_status["status"] == "failed"
    assert "Access denied" in f2_status["error_message"]

    f3_status = conn.execute("SELECT status, error_message FROM action_items WHERE original_path = ?", (canonicalize_path(f3_path),)).fetchone()
    assert f3_status["status"] == "failed"
    assert "Cancelled" in f3_status["error_message"]
