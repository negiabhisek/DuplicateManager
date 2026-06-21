import csv
import json
import sqlite3
import pytest
from pathlib import Path

from duplicatemanager.core.exact_duplicates import ExactDuplicateFile, ExactDuplicateGroup, PhysicalFileGroup
from duplicatemanager.core.keeper import KeeperEngine
from duplicatemanager.core.reports import export_report_csv, export_report_json, generate_report_data
from duplicatemanager.persistence import initialize_database, add_action_item, create_action


def test_generate_report_data(tmp_path):
    db_path = tmp_path / "test_reports.db"
    bootstrap = initialize_database(db_path)
    assert bootstrap.integrity_ok

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Setup file records
    f1 = ExactDuplicateFile(
        file_id=1,
        canonical_path="F:/Photos/Normal/file1.jpg",
        display_path="Normal/file1.jpg",
        size_bytes=100,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id_fs=1,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=0,
    )
    f2 = ExactDuplicateFile(
        file_id=2,
        canonical_path="F:/Photos/Normal/file2.jpg",
        display_path="Normal/file2.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=2,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=0,
    )

    pg1 = PhysicalFileGroup(physical_identity_key=("inode", 1, 1), files=[f1])
    pg2 = PhysicalFileGroup(physical_identity_key=("inode", 1, 2), files=[f2])
    group = ExactDuplicateGroup(full_hash="hash123", size_bytes=100, physical_files=[pg1, pg2], relationships=set())

    keeper_engine = KeeperEngine()
    
    # Generate report without DB connection (all action statuses should be "none")
    rows = generate_report_data([group], keeper_engine)
    assert len(rows) == 2
    assert rows[0]["group_id"] == "hash123"
    assert rows[0]["hash"] == "hash123"
    assert rows[0]["similarity_score"] == "N/A"
    assert rows[0]["action_status"] == "none"
    # f1 is selected as keeper because it is older
    assert rows[0]["is_keeper"] is True 
    assert rows[1]["is_keeper"] is False

    # Mock an action status in the DB
    with conn:
        action_id = create_action(conn, "backup")
        add_action_item(conn, action_id, 2, "F:/Photos/Normal/file2.jpg", None, "backup", "completed")

    rows_with_db = generate_report_data([group], keeper_engine, conn)
    assert rows_with_db[0]["action_status"] == "none"
    assert rows_with_db[1]["action_status"] == "completed"

    # Export to CSV
    csv_file = tmp_path / "report.csv"
    export_report_csv(str(csv_file), [group], keeper_engine, conn)
    assert csv_file.exists()

    with open(csv_file, "r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))
        assert len(reader) == 2
        assert reader[0]["group_id"] == "hash123"
        assert reader[1]["action_status"] == "completed"

    # Export to JSON
    json_file = tmp_path / "report.json"
    export_report_json(str(json_file), [group], keeper_engine, conn)
    assert json_file.exists()

    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        assert len(data) == 2
        assert data[0]["group_id"] == "hash123"
        assert data[1]["action_status"] == "completed"
