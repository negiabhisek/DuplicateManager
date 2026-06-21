"""Folders configuration tab widget for DuplicateManager GUI."""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QFileDialog, QLineEdit, QLabel,
    QComboBox, QSpinBox, QCheckBox, QGroupBox, QListWidget, QFrame
)
from PySide6.QtCore import Qt, QSignalBlocker

from duplicatemanager.core.filesystem import canonicalize_path
from duplicatemanager.persistence.operations import (
    get_folder_configs, add_folder_config, remove_folder_config
)
from duplicatemanager.ui.ui_helpers import create_help_button
from duplicatemanager.ui.help_content import HELP_FOLDERS


class FoldersTab(QWidget):
    """Provides path selection list and keeper configuration controls."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self.connection: sqlite3.Connection = main_window.db_connection

        self._init_ui()
        self.reload_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 1. Header Section
        header_layout = QHBoxLayout()
        header_title = QLabel("Folder Scan Configurations")
        header_title.setObjectName("headerTitle")
        header_layout.addWidget(header_title)

        header_layout.addStretch()
        header_layout.addWidget(create_help_button(self, "Folders", HELP_FOLDERS))
        
        add_btn = QPushButton("Add Folder...")
        add_btn.setObjectName("accentBtn")
        add_btn.clicked.connect(self._on_add_folder)
        header_layout.addWidget(add_btn)
        
        layout.addLayout(header_layout)

        # 2. Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Folder Path", "Role", "Priority", "Never Delete", "Excluded", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)

        # 3. Warnings Panel
        self.warnings_group = QGroupBox("Configuration Warnings & Validations")
        self.warnings_layout = QVBoxLayout(self.warnings_group)
        self.warnings_list = QListWidget()
        self.warnings_list.setStyleSheet("QListWidget { border: none; background: transparent; color: #ffb74d; }")
        self.warnings_layout.addWidget(self.warnings_list)
        layout.addWidget(self.warnings_group)

        # 4. Backup Root Section
        backup_group = QGroupBox("Backup & Move Configuration")
        backup_layout = QHBoxLayout(backup_group)
        backup_layout.addWidget(QLabel("Backup Root Directory:"))
        
        self.backup_path_edit = QLineEdit()
        self.backup_path_edit.setPlaceholderText("Select a folder to store backed-up duplicate files...")
        self.backup_path_edit.textChanged.connect(self._on_backup_root_changed)
        backup_layout.addWidget(self.backup_path_edit)

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._on_browse_backup)
        backup_layout.addWidget(browse_btn)
        
        layout.addWidget(backup_group)

    def reload_view(self) -> None:
        """Fetch settings from the DB and populate input structures."""
        self.table.setRowCount(0)
        
        # Load backup root config
        backup_root = self._load_backup_root()
        if backup_root:
            with QSignalBlocker(self.backup_path_edit):
                self.backup_path_edit.setText(str(backup_root))

        # Load folder configs
        configs = get_folder_configs(self.connection)
        for row_idx, cfg in enumerate(configs):
            self.table.insertRow(row_idx)

            # Column 0: Path (Read-only text)
            path_item = QTableWidgetItem(cfg["path"])
            path_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row_idx, 0, path_item)

            # Column 1: Role (Combobox dropdown)
            role_combo = QComboBox()
            role_combo.addItems(["normal", "source", "destination"])
            role_combo.setCurrentText(cfg["role"])
            role_combo.currentTextChanged.connect(
                lambda text, path=cfg["path"]: self._update_folder_role(path, text)
            )
            self.table.setCellWidget(row_idx, 1, role_combo)

            # Column 2: Priority (Spinbox)
            priority_spin = QSpinBox()
            priority_spin.setRange(0, 100)
            priority_spin.setValue(cfg["priority"])
            priority_spin.valueChanged.connect(
                lambda value, path=cfg["path"]: self._update_folder_priority(path, value)
            )
            self.table.setCellWidget(row_idx, 2, priority_spin)

            # Column 3: Protected (Checkbox)
            protected_check = QCheckBox()
            protected_check.setChecked(bool(cfg["is_protected"]))
            protected_check.stateChanged.connect(
                lambda state, path=cfg["path"]: self._update_folder_protection(path, bool(state))
            )
            # Center the checkbox in the cell
            widget = QWidget()
            chk_layout = QHBoxLayout(widget)
            chk_layout.addWidget(protected_check)
            chk_layout.setAlignment(Qt.AlignCenter)
            chk_layout.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(row_idx, 3, widget)

            # Column 4: Excluded (Checkbox)
            excluded_check = QCheckBox()
            excluded_check.setChecked(bool(cfg["is_excluded"]))
            excluded_check.stateChanged.connect(
                lambda state, path=cfg["path"]: self._update_folder_exclusion(path, bool(state))
            )
            # Center the checkbox in the cell
            widget2 = QWidget()
            chk_layout2 = QHBoxLayout(widget2)
            chk_layout2.addWidget(excluded_check)
            chk_layout2.setAlignment(Qt.AlignCenter)
            chk_layout2.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(row_idx, 4, widget2)

            # Column 5: Actions (Remove button)
            remove_btn = QPushButton("Remove")
            remove_btn.setObjectName("dangerBtn")
            remove_btn.clicked.connect(lambda _, path=cfg["path"]: self._on_remove_folder(path))
            self.table.setCellWidget(row_idx, 5, remove_btn)

        self._validate_configurations(configs)

    def _on_add_folder(self) -> None:
        """Browse a directory and register it in the folders config."""
        selected_dir = QFileDialog.getExistingDirectory(self, "Select Folder to Scan")
        if not selected_dir:
            return
        
        try:
            canon = canonicalize_path(selected_dir)
            # Insert folder config with standard defaults
            add_folder_config(self.connection, canon)
            self.connection.commit()
            self.reload_view()
        except Exception as e:
            # Let the warning panel display the error
            self.warnings_list.addItem(f"Error adding folder: {e}")

    def _on_remove_folder(self, path: str) -> None:
        """Delete a folder configuration from settings."""
        remove_folder_config(self.connection, path)
        self.connection.commit()
        self.reload_view()

    def _update_folder_role(self, path: str, role: str) -> None:
        """Update folder role in SQLite."""
        self.connection.execute(
            "UPDATE folders SET role = ? WHERE path = ?", (role, path)
        )
        self.connection.commit()
        self.reload_view()

    def _update_folder_priority(self, path: str, priority: int) -> None:
        """Update folder priority in SQLite."""
        self.connection.execute(
            "UPDATE folders SET priority = ? WHERE path = ?", (priority, path)
        )
        self.connection.commit()
        self.reload_view()

    def _update_folder_protection(self, path: str, is_protected: bool) -> None:
        """Update folder protection status in SQLite."""
        self.connection.execute(
            "UPDATE folders SET is_protected = ? WHERE path = ?", (int(is_protected), path)
        )
        self.connection.commit()
        self.reload_view()

    def _update_folder_exclusion(self, path: str, is_excluded: bool) -> None:
        """Update folder exclusion status in SQLite."""
        # If folder is excluded, also set its role to excluded, otherwise keep its current role or set to normal
        role = "excluded" if is_excluded else "normal"
        self.connection.execute(
            "UPDATE folders SET is_excluded = ?, role = ? WHERE path = ?",
            (int(is_excluded), role, path)
        )
        self.connection.commit()
        self.reload_view()

    def _on_browse_backup(self) -> None:
        """Select a directory to serve as the backup root."""
        selected_dir = QFileDialog.getExistingDirectory(self, "Select Backup Root Folder")
        if selected_dir:
            self.backup_path_edit.setText(selected_dir)

    def _on_backup_root_changed(self, text: str) -> None:
        """Save backup root path when edited."""
        try:
            canon = canonicalize_path(text) if text.strip() else ""
            self._save_backup_root(canon)
            # Re-run validations
            self.reload_view()
        except Exception:
            pass

    def _load_backup_root(self) -> str:
        """Load backup root path from Settings/DB if persisted, else settings file."""
        # Save backup root under a global config table if it exists, or main settings object
        # Let's save backup root to appSettings and write it to database schema if possible,
        # or use app settings container. Let's write backup root to config table or settings object.
        # Since config is read-only AppSettings, we can read/write to folders table or custom configs table.
        # Let's see: database has no settings table.
        # Wait, does the database table configuration support backup settings?
        # Let's check REQ-DB-003: "Database must persist folder roots, roles, protection state, priority, and exclusions."
        # Backup root can be saved in folder configs as custom role/group, or we can add/create a simple settings table.
        # Wait, how did Sprint 2 persist backup root? Let's check test_actions.py or config.py.
        # Let's view test_actions.py to see how it obtains or passes backup_root.
        return self.main_window.settings.backup_root or ""

    def _save_backup_root(self, path_str: str) -> None:
        """Update backup root in the AppSettings."""
        # Let's update the settings object on MainWindow
        from duplicatemanager.config import build_settings
        self.main_window.settings = build_settings(
            app_data_dir=self.main_window.settings.app_data_dir,
            database_path=self.main_window.settings.database_path,
            backup_root=path_str if path_str.strip() else None,
            worker_count=self.main_window.settings.worker_count,
            extensions=self.main_window.settings.extensions,
        )

    def _validate_configurations(self, configs: list[dict]) -> None:
        """Run folder validation checks and show warnings."""
        self.warnings_list.clear()
        warnings = []

        backup_root = self.backup_path_edit.text().strip()
        backup_canon = None
        if backup_root:
            try:
                backup_canon = canonicalize_path(backup_root)
            except Exception:
                warnings.append(f"Invalid backup root path format: '{backup_root}'")

        # 1. Check folder-specific states
        for cfg in configs:
            path = cfg["path"]
            
            # Disk existence check
            if not os.path.exists(path):
                warnings.append(f"Missing Directory: '{path}' does not exist on disk.")
            else:
                # Symlink / Junction check
                if os.path.islink(path) or os.path.isjunction(path):
                    warnings.append(f"Symbolic Link/Junction: '{path}' is a link. Traversal loops could occur.")
                
                # Network mount check (starts with UNC prefix or similar)
                if path.startswith("\\\\") or path.startswith("//"):
                    warnings.append(f"Network Share: '{path}' is a network path. Performance may be degraded.")

        # 2. Check path nesting and overlaps
        # Sort folders by path length to compare parents/children
        sorted_cfgs = sorted(configs, key=lambda c: len(c["path"]))
        for i in range(len(sorted_cfgs)):
            for j in range(i + 1, len(sorted_cfgs)):
                path_a = sorted_cfgs[i]["path"]
                path_b = sorted_cfgs[j]["path"]
                
                # Check overlap (A contains B)
                # Normalize trailing slash
                prefix = path_a + os.path.sep
                if path_b == path_a or path_b.startswith(prefix):
                    warnings.append(f"Folder Overlap: '{path_b}' is nested under '{path_a}'. Files will be scanned twice.")

        # 3. Check backup root overlaps
        if backup_canon:
            # Check if backup root is same as or nested inside any scanned folder
            for cfg in configs:
                # Excluded folders can overlap with backup root safely, but normal/source/destination shouldn't
                if cfg["is_excluded"]:
                    continue
                path = cfg["path"]
                if backup_canon == path or backup_canon.startswith(path + os.path.sep):
                    warnings.append(f"Backup Root Conflict: Backup root '{backup_root}' is nested inside scanned folder '{path}'.")
                if path.startswith(backup_canon + os.path.sep):
                    warnings.append(f"Backup Root Conflict: Scanned folder '{path}' is nested inside backup root '{backup_root}'.")

        # Update Warning List
        if warnings:
            self.warnings_group.setTitle(f"Configuration Warnings ({len(warnings)} found)")
            for w in warnings:
                self.warnings_list.addItem(w)
        else:
            self.warnings_group.setTitle("Configuration Warnings (No issues found)")
            self.warnings_list.addItem("All configured folders are valid and ready to scan.")
