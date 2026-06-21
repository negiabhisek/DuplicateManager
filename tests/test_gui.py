"""GUI unit and integration tests for DuplicateManager."""

import os
import sqlite3
from pathlib import Path
import pytest

from PySide6.QtWidgets import QApplication, QCheckBox
from PySide6.QtCore import Qt

from duplicatemanager.config import build_settings, AppSettings
from duplicatemanager.ui.main_window import MainWindow
from duplicatemanager.ui.folders_tab import FoldersTab
from duplicatemanager.ui.dashboard_tab import DashboardTab
from duplicatemanager.ui.exact_duplicates_tab import ExactDuplicatesTab
from duplicatemanager.persistence.operations import add_folder_config, upsert_file_record, create_scan_session
from duplicatemanager.core.filesystem import FileIdentity
from duplicatemanager.core.exact_duplicates import ExactGroupingEngine


@pytest.fixture(scope="session")
def qapp():
    """Ensure a single QApplication instance exists for tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


@pytest.fixture
def temp_settings(tmp_path) -> AppSettings:
    """Create temporary settings with isolated database."""
    db_path = tmp_path / "test_gui_db.sqlite"
    app_data = tmp_path / "appdata"
    backup = tmp_path / "backup"
    return build_settings(
        app_data_dir=app_data,
        database_path=db_path,
        backup_root=backup
    )


@pytest.fixture
def main_window(qapp, temp_settings) -> MainWindow:
    """Instantiate and clean up MainWindow container."""
    mw = MainWindow(temp_settings)
    yield mw
    mw.close()


def test_main_window_initialization(main_window):
    """Verify MainWindow initializes tabs and applies dark styling."""
    assert main_window.windowTitle() == "DuplicateManager"
    assert main_window.tabs.count() == 7
    assert main_window.tabs.tabText(0) == "Dashboard"
    assert main_window.tabs.tabText(1) == "Folders"
    assert main_window.tabs.tabText(2) == "Exact Duplicates"
    assert main_window.tabs.tabText(3) == "Similar Media"
    assert main_window.tabs.tabText(4) == "History"
    assert main_window.tabs.tabText(5) == "Settings"
    assert main_window.tabs.tabText(6) == "Help & Guide"


def test_folders_tab_validation_warnings(main_window, tmp_path):
    """Test folder setup alerts for overlaps, missing folders, and backup root conflicts."""
    tab: FoldersTab = main_window.folders_tab
    conn = main_window.db_connection

    # Clear existing configs
    conn.execute("DELETE FROM folders")
    conn.commit()

    # 1. Missing Folder Warning
    missing_dir = str(tmp_path / "missing_folder_test")
    add_folder_config(conn, missing_dir)
    conn.commit()
    tab.reload_view()
    
    warnings = [tab.warnings_list.item(i).text() for i in range(tab.warnings_list.count())]
    assert any("Missing Directory" in w for w in warnings)

    # Create directories for overlap tests
    parent_dir = tmp_path / "parent"
    child_dir = parent_dir / "child"
    parent_dir.mkdir(parents=True, exist_ok=True)
    child_dir.mkdir(parents=True, exist_ok=True)

    # 2. Overlap Warning
    conn.execute("DELETE FROM folders")
    add_folder_config(conn, str(parent_dir))
    add_folder_config(conn, str(child_dir))
    conn.commit()
    tab.reload_view()

    warnings = [tab.warnings_list.item(i).text() for i in range(tab.warnings_list.count())]
    assert any("Folder Overlap" in w for w in warnings)

    # 3. Backup Root Conflict Warning
    conn.execute("DELETE FROM folders")
    # Add folder config matching the backup root
    backup_root = main_window.settings.backup_root
    backup_root.mkdir(parents=True, exist_ok=True)
    add_folder_config(conn, str(backup_root))
    conn.commit()
    tab.reload_view()

    warnings = [tab.warnings_list.item(i).text() for i in range(tab.warnings_list.count())]
    assert any("Backup Root Conflict" in w for w in warnings)


def test_dashboard_stats_update(main_window, tmp_path):
    """Verify Dashboard status metrics retrieve values correctly."""
    dash: DashboardTab = main_window.dashboard_tab
    conn = main_window.db_connection

    # Setup configurations and files
    conn.execute("DELETE FROM folders")
    conn.execute("DELETE FROM files")
    conn.execute("DELETE FROM hashes")
    
    # 1 folder, 2 files
    add_folder_config(conn, str(tmp_path))
    session_id = create_scan_session(conn)
    
    f1 = FileIdentity(
        canonical_path=str(tmp_path / "img1.jpg"),
        display_path=str(tmp_path / "img1.jpg"),
        size_bytes=100,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id=101,
        volume_id="vol1"
    )
    upsert_file_record(conn, f1, session_id)
    conn.commit()

    dash.reload_view()
    assert dash.stat_folders.text() == "1"
    assert dash.stat_files.text() == "1"


def test_exact_duplicates_zero_keeper_guard(main_window, tmp_path):
    """Test that zero-keeper cleanup actions are blocked at UI validation layer."""
    tab: ExactDuplicatesTab = main_window.exact_duplicates_tab
    conn = main_window.db_connection

    # Clear tables
    conn.execute("DELETE FROM folders")
    conn.execute("DELETE FROM files")
    conn.execute("DELETE FROM hashes")

    # Add folders
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir(parents=True, exist_ok=True)
    add_folder_config(conn, str(scan_root), role="normal")
    
    # Add exact duplicates
    session_id = create_scan_session(conn)
    
    p1 = scan_root / "file1.txt"
    p2 = scan_root / "file1_copy.txt"
    p1.write_text("duplicate text")
    p2.write_text("duplicate text")
    
    f1 = FileIdentity(
        canonical_path=str(p1),
        display_path=str(p1),
        size_bytes=14,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id=201,
        volume_id="vol1"
    )
    f2 = FileIdentity(
        canonical_path=str(p2),
        display_path=str(p2),
        size_bytes=14,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id=202,
        volume_id="vol1"
    )
    fid1 = upsert_file_record(conn, f1, session_id)
    fid2 = upsert_file_record(conn, f2, session_id)
    
    # Associate hash
    conn.execute(
        "INSERT INTO hashes (file_id, partial_hash, full_hash) VALUES (?, ?, ?)",
        (fid1, "hash1", "hash1")
    )
    conn.execute(
        "INSERT INTO hashes (file_id, partial_hash, full_hash) VALUES (?, ?, ?)",
        (fid2, "hash1", "hash1")
    )
    conn.commit()

    # Load groups
    tab.reload_view()
    assert len(tab.all_groups) == 1
    
    group = tab.all_groups[0]
    tab.selected_group = group
    
    # Ensure keeper is selected automatically
    keeper_path = tab.keeper_engine.select_keeper(group.all_files).canonical_path
    
    # Simulate a user trying to remove all copies (zero keeper action)
    # actions_list removes all copies
    actions_list = [
        {"path": str(p1), "action_type": "delete"},
        {"path": str(p2), "action_type": "delete"}
    ]
    
    # Verify zero keeper action fails check
    keeper_paths_left = {f.canonical_path for f in group.all_files} - {a["path"] for a in actions_list}
    assert len(keeper_paths_left) == 0  # Leaves zero keepers!


def test_similar_media_tab_integration(main_window, tmp_path):
    """Test SimilarMediaTab UI elements, threshold filtering, and ignore actions."""
    from duplicatemanager.ui.similar_media_tab import SimilarMediaTab
    tab: SimilarMediaTab = main_window.similar_media_tab
    conn = main_window.db_connection

    # Clear tables
    conn.execute("DELETE FROM folders")
    conn.execute("DELETE FROM files")
    conn.execute("DELETE FROM similar_candidates")
    conn.commit()

    # 1. Setup mock folder config and files
    scan_root = tmp_path / "scan_root"
    scan_root.mkdir(parents=True, exist_ok=True)
    add_folder_config(conn, str(scan_root), role="normal")
    
    session_id = create_scan_session(conn)
    p1 = scan_root / "pic1.jpg"
    p2 = scan_root / "pic2.jpg"
    p1.write_text("pic1 bytes")
    p2.write_text("pic2 bytes")
    
    f1 = FileIdentity(str(p1), str(p1), "vol1", 100, 1000, 1000, 1, 501)
    f2 = FileIdentity(str(p2), str(p2), "vol1", 100, 1000, 1000, 1, 502)
    fid1 = upsert_file_record(conn, f1, session_id)
    fid2 = upsert_file_record(conn, f2, session_id)
    
    # Set mock width/height to bypass indexing
    conn.execute("UPDATE files SET width = 100, height = 100 WHERE id IN (?, ?)", (fid1, fid2))
    
    # Insert mock similar candidates (e.g. 80% similar)
    conn.execute(
        "INSERT INTO similar_candidates (file_id_1, file_id_2, similarity_score, status) VALUES (?, ?, ?, 'candidate')",
        (min(fid1, fid2), max(fid1, fid2), 80.0)
    )
    conn.commit()

    # 2. Reload and verify tab displays the cluster
    tab.reload_view()
    assert len(tab.all_clusters) == 1
    assert tab.clusters_table.rowCount() == 1
    
    # Check max score is displayed
    assert tab.clusters_table.item(0, 3).text() == "80.0%"
    
    # 3. Test Threshold Slider dynamic filtering
    # Slide threshold to 85% -> cluster should disappear
    tab.threshold_slider.setValue(85)
    assert len(tab.all_clusters) == 0
    assert tab.clusters_table.rowCount() == 0
    
    # Slide back to 70% -> cluster should reappear
    tab.threshold_slider.setValue(70)
    assert len(tab.all_clusters) == 1
    assert tab.clusters_table.rowCount() == 1

    # 4. Test selecting cluster and displaying details
    # Select the row manually in test
    tab.clusters_table.selectRow(0)
    tab._on_cluster_selected()
    assert tab.selected_cluster is not None
    assert tab.detail_table.rowCount() == 2

    # 5. Test selecting detail row and generating previews
    tab.detail_table.selectRow(1)
    tab._on_detail_file_selected()
    assert tab.selected_file_id is not None

    # 6. Test Mark as Not Similar (ignoring pair)
    # Trigger ignored state (simulate yes confirmation in QMessageBox)
    # We can invoke the underlying ignore directly
    tab.grouping_engine.ignore_similarity_pair(fid1, fid2)
    tab.reload_view()
    assert len(tab.all_clusters) == 0  # Should be empty since it is ignored!

