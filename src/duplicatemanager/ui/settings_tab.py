"""Settings configuration tab widget for DuplicateManager GUI."""

from __future__ import annotations

import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QGroupBox, QLineEdit, QSpinBox, QMessageBox, QFrame,
    QComboBox, QDoubleSpinBox
)
from PySide6.QtCore import Qt

from duplicatemanager.persistence.database import initialize_database
from duplicatemanager.config import save_settings, build_settings, ExtensionSettings
from duplicatemanager.ui.ui_helpers import create_help_button
from duplicatemanager.ui.help_content import HELP_SETTINGS


class SettingsTab(QWidget):
    """Provides configuration adjustments and database recovery options."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self.connection: sqlite3.Connection = main_window.db_connection
        self._loading = False

        self._init_ui()
        self.reload_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # 1. Header
        header_layout = QHBoxLayout()
        header_title = QLabel("Application Settings")
        header_title.setObjectName("headerTitle")
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(create_help_button(self, "Settings", HELP_SETTINGS))
        layout.addLayout(header_layout)

        # 2. Database Config Group
        db_group = QGroupBox("Database Configuration")
        db_layout = QVBoxLayout(db_group)
        db_layout.setSpacing(10)

        db_path_layout = QHBoxLayout()
        db_path_layout.addWidget(QLabel("Database File Location:"))
        self.db_path_edit = QLineEdit()
        self.db_path_edit.setReadOnly(True)
        db_path_layout.addWidget(self.db_path_edit)
        db_layout.addLayout(db_path_layout)

        # Rebuild DB Action
        db_layout.addWidget(QLabel("If the database becomes corrupted or indexing metadata goes out of sync, you can rebuild it below."))
        self.rebuild_btn = QPushButton("Reset & Rebuild Database")
        self.rebuild_btn.setObjectName("dangerBtn")
        self.rebuild_btn.clicked.connect(self._on_rebuild_db)
        db_layout.addWidget(self.rebuild_btn)

        layout.addWidget(db_group)

        # 3. Scanner Options Config Group
        scan_group = QGroupBox("Scanner Options")
        scan_layout = QVBoxLayout(scan_group)
        scan_layout.setSpacing(10)

        workers_layout = QHBoxLayout()
        workers_layout.addWidget(QLabel("Concurrent Worker Threads:"))
        self.workers_spin = QSpinBox()
        self.workers_spin.setRange(1, 16)
        self.workers_spin.setValue(self.main_window.settings.worker_count)
        self.workers_spin.valueChanged.connect(self._save_settings_from_ui)
        workers_layout.addWidget(self.workers_spin)
        workers_layout.addStretch()
        scan_layout.addLayout(workers_layout)

        throttle_layout = QHBoxLayout()
        throttle_layout.addWidget(QLabel("CPU/Disk Throttle Delay (seconds):"))
        self.throttle_spin = QDoubleSpinBox()
        self.throttle_spin.setRange(0.0, 5.0)
        self.throttle_spin.setSingleStep(0.1)
        self.throttle_spin.setDecimals(2)
        self.throttle_spin.setValue(self.main_window.settings.throttle_delay)
        self.throttle_spin.valueChanged.connect(self._save_settings_from_ui)
        throttle_layout.addWidget(self.throttle_spin)
        throttle_layout.addStretch()
        scan_layout.addLayout(throttle_layout)

        action_layout = QHBoxLayout()
        action_layout.addWidget(QLabel("Default Cleanup Action:"))
        self.action_combo = QComboBox()
        self.action_combo.addItems(["Move to OS Trash", "Move to Backup Folder", "Permanent Delete"])
        self.action_combo.currentIndexChanged.connect(self._save_settings_from_ui)
        action_layout.addWidget(self.action_combo)
        action_layout.addStretch()
        scan_layout.addLayout(action_layout)

        incl_layout = QHBoxLayout()
        incl_layout.addWidget(QLabel("Include Extensions (comma-separated):"))
        self.incl_edit = QLineEdit()
        self.incl_edit.setPlaceholderText(".jpg, .png, .mp4 (leave empty for all)")
        self.incl_edit.textChanged.connect(self._save_settings_from_ui)
        incl_layout.addWidget(self.incl_edit)
        scan_layout.addLayout(incl_layout)

        excl_layout = QHBoxLayout()
        excl_layout.addWidget(QLabel("Exclude Extensions (comma-separated):"))
        self.excl_edit = QLineEdit()
        self.excl_edit.setPlaceholderText(".tmp, .bak, .log")
        self.excl_edit.textChanged.connect(self._save_settings_from_ui)
        excl_layout.addWidget(self.excl_edit)
        scan_layout.addLayout(excl_layout)

        layout.addWidget(scan_group)
        layout.addStretch()

    def reload_view(self) -> None:
        """Display configuration states."""
        self._loading = True
        try:
            self.db_path_edit.setText(str(self.main_window.db_path))
            self.workers_spin.setValue(self.main_window.settings.worker_count)
            self.throttle_spin.setValue(self.main_window.settings.throttle_delay)
            
            action_map = {"trash": 0, "backup": 1, "delete": 2}
            self.action_combo.setCurrentIndex(action_map.get(self.main_window.settings.default_action_mode, 0))
            
            self.incl_edit.setText(", ".join(self.main_window.settings.extensions.include_extensions))
            self.excl_edit.setText(", ".join(self.main_window.settings.extensions.exclude_extensions))
        finally:
            self._loading = False

    def _save_settings_from_ui(self) -> None:
        """Read UI controls and persist to settings file."""
        if self._loading:
            return
        
        inc_ext = [ext.strip().lower() for ext in self.incl_edit.text().split(",") if ext.strip()]
        exc_ext = [ext.strip().lower() for ext in self.excl_edit.text().split(",") if ext.strip()]
        
        inc_ext = [ext if ext.startswith(".") else f".{ext}" for ext in inc_ext]
        exc_ext = [ext if ext.startswith(".") else f".{ext}" for ext in exc_ext]
        
        extensions = ExtensionSettings(
            include_extensions=tuple(inc_ext),
            exclude_extensions=tuple(exc_ext),
        )
        
        action_map = {0: "trash", 1: "backup", 2: "delete"}
        default_action = action_map.get(self.action_combo.currentIndex(), "trash")
        
        self.main_window.settings = build_settings(
            app_data_dir=self.main_window.settings.app_data_dir,
            database_path=self.main_window.settings.database_path,
            backup_root=self.main_window.settings.backup_root,
            worker_count=self.workers_spin.value(),
            throttle_delay=self.throttle_spin.value(),
            default_action_mode=default_action,
            keeper_rules=self.main_window.settings.keeper_rules,
            extensions=extensions,
        )
        save_settings(self.main_window.settings)

    def _on_rebuild_db(self) -> None:
        """Wipes the database and rebuilds all schemas from scratch, keeping configurations if possible."""
        confirm = QMessageBox.question(
            self,
            "Confirm Rebuild",
            "This will delete all indexed files and hashing history. Configured folders will be preserved. Proceed?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            # 1. Close current connection
            self.connection.close()

            # 2. Trigger initialize_database in recovery mode
            db_path = self.main_window.db_path
            if db_path.exists():
                db_path.unlink()

            bootstrap = initialize_database(db_path)
            if not bootstrap.integrity_ok:
                raise RuntimeError("Failed to restore integrity on rebuild.")

            # 3. Re-open connection
            self.main_window.db_connection = sqlite3.connect(db_path)
            self.main_window.db_connection.row_factory = sqlite3.Row
            self.main_window.db_connection.execute("PRAGMA journal_mode = WAL;")
            
            # Sync connection on settings tab reference
            self.connection = self.main_window.db_connection
            
            # Sync connection on all other tabs
            self.main_window.dashboard_tab.connection = self.connection
            self.main_window.folders_tab.connection = self.connection
            self.main_window.exact_duplicates_tab.connection = self.connection
            if hasattr(self.main_window, "similar_media_tab"):
                self.main_window.similar_media_tab.connection = self.connection
            self.main_window.history_tab.connection = self.connection

            QMessageBox.information(self, "Success", "Database rebuild finished. Cache has been cleared.")
            
            # Reload views
            self.reload_view()
            self.main_window.dashboard_tab.reload_view()
            self.main_window.folders_tab.reload_view()
            self.main_window.exact_duplicates_tab.reload_view()
            if hasattr(self.main_window, "similar_media_tab"):
                self.main_window.similar_media_tab.reload_view()
            self.main_window.history_tab.reload_view()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Rebuild failed: {e}")
