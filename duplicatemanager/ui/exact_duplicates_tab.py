"""Exact duplicates review and actions tab widget for DuplicateManager GUI."""

from __future__ import annotations

import os
import sys
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QComboBox, QGroupBox,
    QMessageBox, QSplitter, QMenu, QCheckBox
)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QAction

from duplicatemanager.core.exact_duplicates import ExactGroupingEngine, ExactDuplicateGroup, ExactDuplicateFile
from duplicatemanager.core.keeper import KeeperEngine
from duplicatemanager.core.actions import ActionManager, ActionValidationError
from duplicatemanager.ui.ui_helpers import (
    format_bytes, create_help_button,
    confirm_permanent_delete, show_action_confirmation,
)
from duplicatemanager.ui.help_content import HELP_EXACT_DUPLICATES


def open_file_in_os(path: str) -> None:
    """Open a file using the OS-specific default launcher."""
    if not os.path.exists(path):
        return
    try:
        if os.name == 'nt':
            os.startfile(path)
        elif sys.platform == 'darwin':
            import subprocess
            subprocess.run(['open', path], check=True)
        else:
            import subprocess
            subprocess.run(['xdg-open', path], check=True)
    except Exception:
        pass


def reveal_file_in_os(path: str) -> None:
    """Reveal a file in the OS-specific file explorer."""
    if not os.path.exists(path):
        return
    try:
        if os.name == 'nt':
            import subprocess
            subprocess.run(['explorer', '/select,', os.path.normpath(path)], check=True)
        elif sys.platform == 'darwin':
            import subprocess
            subprocess.run(['open', '-R', path], check=True)
        else:
            import subprocess
            subprocess.run(['xdg-open', os.path.dirname(path)], check=True)
    except Exception:
        pass


class ExactDuplicatesTab(QWidget):
    """Hosts master-detail duplicate review and action triggers."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self.connection: sqlite3.Connection = main_window.db_connection
        self.grouping_engine = ExactGroupingEngine(self.connection)
        self.keeper_engine = KeeperEngine()
        
        self.all_groups: list[ExactDuplicateGroup] = []
        self.selected_group: ExactDuplicateGroup | None = None
        self.file_keepers: dict[str, str] = {}  # group_hash -> keeper_canonical_path

        self._init_ui()
        self.reload_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 1. Header & Filters
        filter_layout = QHBoxLayout()
        header_title = QLabel("Exact Duplicates Review")
        header_title.setObjectName("headerTitle")
        filter_layout.addWidget(header_title)

        filter_layout.addWidget(create_help_button(self, "Exact Duplicates", HELP_EXACT_DUPLICATES))
        
        filter_layout.addStretch()
        filter_layout.addWidget(QLabel("Filter Relationship:"))
        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All", "Source-Destination", "Source-Source", "Destination-Destination", "Normal Scan", "Custom"
        ])
        self.filter_combo.currentTextChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(self.filter_combo)
        
        layout.addLayout(filter_layout)

        # 2. Main Master-Detail Splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left Panel: Groups List Table
        self.groups_table = QTableWidget()
        self.groups_table.setColumnCount(4)
        self.groups_table.setHorizontalHeaderLabels(["Hash", "Size", "Count", "Relationships"])
        self.groups_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.groups_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.groups_table.setSelectionMode(QTableWidget.SingleSelection)
        self.groups_table.itemSelectionChanged.connect(self._on_group_selected)
        splitter.addWidget(self.groups_table)

        # Right Panel: Selected Group Files Detail
        self.detail_group = QGroupBox("Duplicate Group Details")
        detail_layout = QVBoxLayout(self.detail_group)
        
        self.detail_table = QTableWidget()
        self.detail_table.setColumnCount(6)
        self.detail_table.setHorizontalHeaderLabels(["Filename", "Keeper", "Role", "Priority", "Protected", "Path"])
        self.detail_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.detail_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        
        # Right-click context menu trigger
        self.detail_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.detail_table.customContextMenuRequested.connect(self._on_detail_context_menu)
        
        detail_layout.addWidget(self.detail_table)

        # Action Buttons under Detail Table
        actions_layout = QHBoxLayout()
        
        self.backup_btn = QPushButton("Backup Selected")
        self.backup_btn.clicked.connect(lambda: self._execute_group_action("backup"))
        actions_layout.addWidget(self.backup_btn)

        self.trash_btn = QPushButton("Send to Trash")
        self.trash_btn.clicked.connect(lambda: self._execute_group_action("trash"))
        actions_layout.addWidget(self.trash_btn)

        self.delete_btn = QPushButton("Permanent Delete")
        self.delete_btn.setObjectName("dangerBtn")
        self.delete_btn.clicked.connect(lambda: self._execute_group_action("delete"))
        actions_layout.addWidget(self.delete_btn)

        detail_layout.addLayout(actions_layout)
        splitter.addWidget(self.detail_group)
        
        # Set splitter proportions (40% left, 60% right)
        splitter.setSizes([400, 600])
        layout.addWidget(splitter)

    def reload_view(self) -> None:
        """Fetch duplicate groups and reload tables."""
        self.connection = self.main_window.db_connection
        self.grouping_engine = ExactGroupingEngine(self.connection)
        self.all_groups = self.grouping_engine.get_duplicate_groups()
        self._populate_groups_table()

    def _populate_groups_table(self) -> None:
        """Filter and populate the master groups table."""
        filter_text = self.filter_combo.currentText().lower()
        
        self.groups_table.setRowCount(0)
        self.detail_table.setRowCount(0)
        self.selected_group = None

        row_idx = 0
        for group in self.all_groups:
            # Apply relationship filter
            if filter_text != "all":
                match = False
                for rel in group.relationships:
                    if filter_text == "normal scan" and rel == "normal":
                        match = True
                    elif filter_text in rel:
                        match = True
                if not match:
                    continue

            self.groups_table.insertRow(row_idx)
            
            hash_item = QTableWidgetItem(group.full_hash[:12] + "...")
            hash_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            hash_item.setData(Qt.UserRole, group.full_hash)
            
            size_item = QTableWidgetItem(self._format_bytes(group.size_bytes))
            size_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            
            count_item = QTableWidgetItem(str(len(group.all_files)))
            count_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            
            rel_item = QTableWidgetItem(", ".join(group.relationships))
            rel_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

            self.groups_table.setItem(row_idx, 0, hash_item)
            self.groups_table.setItem(row_idx, 1, size_item)
            self.groups_table.setItem(row_idx, 2, count_item)
            self.groups_table.setItem(row_idx, 3, rel_item)
            row_idx += 1

    def _on_filter_changed(self) -> None:
        self._populate_groups_table()

    def _on_group_selected(self) -> None:
        """Triggered when a group is selected in the master table."""
        selected_items = self.groups_table.selectedItems()
        if not selected_items:
            self.detail_table.setRowCount(0)
            self.selected_group = None
            return

        # Retrieve the selected group hash
        group_hash = selected_items[0].data(Qt.UserRole)
        group = next((g for g in self.all_groups if g.full_hash == group_hash), None)
        if not group:
            return

        self.selected_group = group
        self._populate_detail_table(group)

    def _populate_detail_table(self, group: ExactDuplicateGroup) -> None:
        """Populate files details for a specific duplicate group."""
        self.detail_table.setRowCount(0)
        
        # 1. Determine keeper (either cached manual override or rules engine selection)
        keeper_path = self.file_keepers.get(group.full_hash)
        if not keeper_path:
            # Let the keeper rules engine decide the default keeper
            default_keeper = self.keeper_engine.select_keeper(group.all_files)
            keeper_path = default_keeper.canonical_path if default_keeper else ""
            self.file_keepers[group.full_hash] = keeper_path

        # 2. Add files to details view
        for row_idx, f in enumerate(group.all_files):
            self.detail_table.insertRow(row_idx)

            # Column 0: Filename stem
            filename = os.path.basename(f.canonical_path)
            fn_item = QTableWidgetItem(filename)
            fn_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 0, fn_item)

            # Column 1: Keeper Selection Radio / Checkbox mock
            # We can use a CheckBox cell styled as single-select
            keeper_check = QCheckBox()
            keeper_check.setChecked(f.canonical_path == keeper_path)
            keeper_check.stateChanged.connect(
                lambda state, path=f.canonical_path, grp=group: self._on_keeper_changed(grp, path, state)
            )
            
            widget = QWidget()
            chk_layout = QHBoxLayout(widget)
            chk_layout.addWidget(keeper_check)
            chk_layout.setAlignment(Qt.AlignCenter)
            chk_layout.setContentsMargins(0, 0, 0, 0)
            self.detail_table.setCellWidget(row_idx, 1, widget)

            # Column 2: Role
            role_item = QTableWidgetItem(f.folder_role or "N/A")
            role_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 2, role_item)

            # Column 3: Priority
            priority_item = QTableWidgetItem(str(f.priority))
            priority_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 3, priority_item)

            # Column 4: Protected
            prot_text = "Yes" if f.is_protected else "No"
            prot_item = QTableWidgetItem(prot_text)
            prot_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.detail_table.setItem(row_idx, 4, prot_item)

            # Column 5: Full Display Path
            path_item = QTableWidgetItem(f.display_path)
            path_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            path_item.setToolTip(f.canonical_path)
            self.detail_table.setItem(row_idx, 5, path_item)

    def _on_keeper_changed(self, group: ExactDuplicateGroup, selected_path: str, state: int) -> None:
        """Triggered when user toggles keeper checkbox."""
        if state == Qt.Checked:
            # Update cache with the new manually overridden keeper
            self.file_keepers[group.full_hash] = selected_path
            # Refresh details table to uncheck other rows
            self._populate_detail_table(group)

    def _on_detail_context_menu(self, pos: QPoint) -> None:
        """Show context menu for opening files/reveal in explorer."""
        item = self.detail_table.itemAt(pos)
        if not item:
            return
        
        row = self.detail_table.row(item)
        # Path is in Column 5
        path_item = self.detail_table.item(row, 5)
        if not path_item:
            return
        
        file_path = path_item.toolTip()  # We stored the canonical path in toolTip

        menu = QMenu(self)
        open_action = QAction("Open File", self)
        open_action.triggered.connect(lambda: open_file_in_os(file_path))
        menu.addAction(open_action)

        reveal_action = QAction("Reveal in containing folder", self)
        reveal_action.triggered.connect(lambda: reveal_file_in_os(file_path))
        menu.addAction(reveal_action)

        menu.exec(self.detail_table.viewport().mapToGlobal(pos))

    def _execute_group_action(self, action_type: str) -> None:
        """Validates and runs the backup, trash, or delete action on non-keepers of the group."""
        if not self.selected_group:
            QMessageBox.warning(self, "No Selection", "Please select a duplicate group first.")
            return

        group = self.selected_group
        keeper_path = self.file_keepers.get(group.full_hash)
        
        # Files to remove are all files in the group that are NOT the keeper
        files_to_act = [f for f in group.all_files if f.canonical_path != keeper_path]
        
        if not files_to_act:
            QMessageBox.information(self, "No Actions", "No duplicate copies remain to act upon.")
            return

        # Compile list of actions: [{"path": str, "action_type": str}]
        actions_list = [{"path": f.canonical_path, "action_type": action_type} for f in files_to_act]

        # 1. Zero-Keeper Safety Check
        keeper_paths_left = {f.canonical_path for f in group.all_files} - {a["path"] for a in actions_list}
        if len(keeper_paths_left) == 0:
            QMessageBox.critical(
                self, 
                "Safety Violation", 
                "Zero-Keeper Guard: You cannot delete or backup all files in a group. At least one file must be kept."
            )
            return

        # 2. Get summary for detailed confirmation (REQ-SAFE-011)
        backup_root = self.main_window.settings.backup_root
        manager = ActionManager(self.connection)

        try:
            summary = manager.get_action_batch_summary(actions_list)
        except Exception:
            summary = {
                "file_count": len(actions_list),
                "total_size": sum(f.size_bytes for f in files_to_act if hasattr(f, 'size_bytes')),
                "group_count": 1,
            }

        # 3. Show appropriate confirmation dialog
        if action_type == "delete":
            # High-friction permanent delete (REQ-SAFE-010)
            if not confirm_permanent_delete(
                self,
                file_count=summary.get("file_count", len(actions_list)),
                total_size=summary.get("total_size", 0),
            ):
                return
        else:
            # Detailed bulk confirmation (REQ-SAFE-011)
            if not show_action_confirmation(
                self,
                action_type=action_type,
                file_count=summary.get("file_count", len(actions_list)),
                total_size=summary.get("total_size", 0),
                group_count=summary.get("group_count", 1),
            ):
                return

        # 4. Run Actions
        try:
            manager.execute_action_batch(actions_list, backup_root=backup_root)
            QMessageBox.information(self, "Success", f"Action {action_type} completed successfully.")
            
            # Reload application state
            self.reload_view()
            self.main_window.dashboard_tab.reload_view()
            self.main_window.history_tab.reload_view()

        except ActionValidationError as e:
            QMessageBox.critical(self, "Action Failed", f"Validation check failed: {e}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")

    def _format_bytes(self, size_bytes: int) -> str:
        """Format raw byte counts to human-readable strings."""
        return format_bytes(size_bytes)
