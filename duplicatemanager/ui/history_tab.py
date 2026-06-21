import sqlite3
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QGroupBox, QMessageBox, QSplitter,
    QTabWidget
)
from PySide6.QtCore import Qt

from duplicatemanager.core.actions import ActionManager
from duplicatemanager.ui.ui_helpers import create_help_button
from duplicatemanager.ui.help_content import HELP_HISTORY


class HistoryTab(QWidget):
    """Hosts application action history reports, scan sessions, skipped files, and undo triggers."""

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

        # Header
        header_layout = QHBoxLayout()
        header_title = QLabel("Action & Scan History")
        header_title.setObjectName("headerTitle")
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(create_help_button(self, "History", HELP_HISTORY))
        layout.addLayout(header_layout)

        # Tab Widget to separate Actions and Scans
        self.tab_widget = QTabWidget()
        
        # --- TAB 1: ACTIONS HISTORY ---
        actions_tab = QWidget()
        actions_layout = QVBoxLayout(actions_tab)
        actions_layout.setContentsMargins(0, 8, 0, 0)
        
        actions_splitter = QSplitter(Qt.Vertical)
        
        # Top Group: Action Batches
        batches_group = QGroupBox("Executed Action Batches")
        batches_vlayout = QVBoxLayout(batches_group)
        self.batches_table = QTableWidget()
        self.batches_table.setColumnCount(5)
        self.batches_table.setHorizontalHeaderLabels(["Batch ID", "Created At", "Action Type", "Status", "Actions"])
        self.batches_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.batches_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.batches_table.setSelectionMode(QTableWidget.SingleSelection)
        self.batches_table.itemSelectionChanged.connect(self._on_batch_selected)
        batches_vlayout.addWidget(self.batches_table)
        actions_splitter.addWidget(batches_group)
        
        # Bottom Group: Batch Item Details
        details_group = QGroupBox("Batch Item Details")
        details_vlayout = QVBoxLayout(details_group)
        self.details_table = QTableWidget()
        self.details_table.setColumnCount(5)
        self.details_table.setHorizontalHeaderLabels(["Item ID", "Original Path", "Backup Path", "Status", "Error / Result"])
        self.details_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.details_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.details_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.details_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.details_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        details_vlayout.addWidget(self.details_table)
        actions_splitter.addWidget(details_group)
        
        actions_layout.addWidget(actions_splitter)
        self.tab_widget.addTab(actions_tab, "Cleanup Actions")

        # --- TAB 2: SCANS HISTORY ---
        scans_tab = QWidget()
        scans_layout = QVBoxLayout(scans_tab)
        scans_layout.setContentsMargins(0, 8, 0, 0)
        
        scans_splitter = QSplitter(Qt.Vertical)
        
        # Top Group: Scan Sessions
        sessions_group = QGroupBox("Scan Sessions")
        sessions_vlayout = QVBoxLayout(sessions_group)
        self.sessions_table = QTableWidget()
        self.sessions_table.setColumnCount(4)
        self.sessions_table.setHorizontalHeaderLabels(["Session ID", "Started At", "Completed At", "Status"])
        self.sessions_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.sessions_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.sessions_table.setSelectionMode(QTableWidget.SingleSelection)
        self.sessions_table.itemSelectionChanged.connect(self._on_session_selected)
        sessions_vlayout.addWidget(self.sessions_table)
        scans_splitter.addWidget(sessions_group)
        
        # Bottom Group: Skipped Files & Errors
        skipped_group = QGroupBox("Skipped Files & Traversal Errors")
        skipped_vlayout = QVBoxLayout(skipped_group)
        self.skipped_table = QTableWidget()
        self.skipped_table.setColumnCount(4)
        self.skipped_table.setHorizontalHeaderLabels(["ID", "Path", "Reason", "Logged At"])
        self.skipped_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.skipped_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.skipped_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.skipped_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        skipped_vlayout.addWidget(self.skipped_table)
        scans_splitter.addWidget(skipped_group)
        
        scans_layout.addWidget(scans_splitter)
        self.tab_widget.addTab(scans_tab, "Scan Sessions")

        layout.addWidget(self.tab_widget)

    def reload_view(self) -> None:
        """Fetch past action logs, scan sessions and refresh layouts."""
        self.batches_table.setRowCount(0)
        self.details_table.setRowCount(0)
        self.sessions_table.setRowCount(0)
        self.skipped_table.setRowCount(0)

        # 1. Populate Cleanup Actions Tab
        try:
            cursor = self.connection.execute(
                "SELECT id, created_at, action_type, status FROM actions ORDER BY id DESC"
            )
            rows = cursor.fetchall()
            
            for row_idx, row in enumerate(rows):
                self.batches_table.insertRow(row_idx)
                
                batch_id = row["id"]
                
                id_item = QTableWidgetItem(str(batch_id))
                id_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                dt_str = row["created_at"]
                try:
                    dt = datetime.fromisoformat(dt_str)
                    formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    formatted_time = dt_str
                
                time_item = QTableWidgetItem(formatted_time)
                time_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                type_item = QTableWidgetItem(row["action_type"].upper())
                type_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                status_item = QTableWidgetItem(row["status"].upper())
                status_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

                self.batches_table.setItem(row_idx, 0, id_item)
                self.batches_table.setItem(row_idx, 1, time_item)
                self.batches_table.setItem(row_idx, 2, type_item)
                self.batches_table.setItem(row_idx, 3, status_item)

                if row["action_type"] == "backup" and row["status"] == "completed":
                    undo_btn = QPushButton("Undo Backup")
                    undo_btn.clicked.connect(lambda _, bid=batch_id: self._on_undo_backup(bid))
                    self.batches_table.setCellWidget(row_idx, 4, undo_btn)
                else:
                    empty_item = QTableWidgetItem("N/A")
                    empty_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                    self.batches_table.setItem(row_idx, 4, empty_item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load action history: {e}")

        # 2. Populate Scan Sessions Tab
        try:
            cursor = self.connection.execute(
                "SELECT id, started_at, completed_at, status FROM scan_sessions ORDER BY id DESC"
            )
            sessions = cursor.fetchall()
            
            for row_idx, session in enumerate(sessions):
                self.sessions_table.insertRow(row_idx)
                
                id_item = QTableWidgetItem(str(session["id"]))
                id_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                start_str = session["started_at"] or ""
                try:
                    dt = datetime.fromisoformat(start_str)
                    start_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    start_time = start_str
                    
                start_item = QTableWidgetItem(start_time)
                start_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                comp_str = session["completed_at"] or ""
                try:
                    dt = datetime.fromisoformat(comp_str)
                    comp_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    comp_time = comp_str
                    
                comp_item = QTableWidgetItem(comp_time or "Interrupted")
                comp_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                status_item = QTableWidgetItem(session["status"].upper())
                status_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

                self.sessions_table.setItem(row_idx, 0, id_item)
                self.sessions_table.setItem(row_idx, 1, start_item)
                self.sessions_table.setItem(row_idx, 2, comp_item)
                self.sessions_table.setItem(row_idx, 3, status_item)

            # Initially populate all skipped files
            self._load_skipped_files(None)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load scan sessions: {e}")

    def _on_batch_selected(self) -> None:
        """Fetch item details for the selected batch."""
        selected_items = self.batches_table.selectedItems()
        if not selected_items:
            self.details_table.setRowCount(0)
            return

        selected_row = self.batches_table.currentRow()
        batch_id_item = self.batches_table.item(selected_row, 0)
        if not batch_id_item:
            return
        
        batch_id = int(batch_id_item.text())

        self.details_table.setRowCount(0)
        try:
            cursor = self.connection.execute(
                """
                SELECT id, original_path, backup_path, status, error_message
                FROM action_items
                WHERE action_id = ?
                ORDER BY id
                """,
                (batch_id,)
            )
            items = cursor.fetchall()
            
            for row_idx, item in enumerate(items):
                self.details_table.insertRow(row_idx)
                
                item_id = QTableWidgetItem(str(item["id"]))
                item_id.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                orig_path = QTableWidgetItem(item["original_path"])
                orig_path.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                back_path = QTableWidgetItem(item["backup_path"] or "")
                back_path.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                status_item = QTableWidgetItem(item["status"].upper())
                status_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                err_text = item["error_message"] or "Success"
                err_item = QTableWidgetItem(err_text)
                err_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

                self.details_table.setItem(row_idx, 0, item_id)
                self.details_table.setItem(row_idx, 1, orig_path)
                self.details_table.setItem(row_idx, 2, back_path)
                self.details_table.setItem(row_idx, 3, status_item)
                self.details_table.setItem(row_idx, 4, err_item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load batch item details: {e}")

    def _on_session_selected(self) -> None:
        """Filter skipped files to the selected session ID."""
        selected_items = self.sessions_table.selectedItems()
        if not selected_items:
            self._load_skipped_files(None)
            return

        selected_row = self.sessions_table.currentRow()
        session_id_item = self.sessions_table.item(selected_row, 0)
        if not session_id_item:
            self._load_skipped_files(None)
            return
        
        session_id = int(session_id_item.text())
        self._load_skipped_files(session_id)

    def _load_skipped_files(self, session_id: int | None) -> None:
        """Load skipped file records from DB, optionally filtered by session_id."""
        self.skipped_table.setRowCount(0)
        try:
            if session_id is not None:
                query = "SELECT id, path, reason, created_at FROM skipped_files WHERE scan_session_id = ? ORDER BY id DESC"
                params = (session_id,)
            else:
                query = "SELECT id, path, reason, created_at FROM skipped_files ORDER BY id DESC"
                params = ()

            cursor = self.connection.execute(query, params)
            rows = cursor.fetchall()
            
            for row_idx, row in enumerate(rows):
                self.skipped_table.insertRow(row_idx)
                
                id_item = QTableWidgetItem(str(row["id"]))
                id_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                path_item = QTableWidgetItem(row["path"])
                path_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                reason_item = QTableWidgetItem(row["reason"])
                reason_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                
                dt_str = row["created_at"]
                try:
                    dt = datetime.fromisoformat(dt_str)
                    formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    formatted_time = dt_str
                    
                time_item = QTableWidgetItem(formatted_time)
                time_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

                self.skipped_table.setItem(row_idx, 0, id_item)
                self.skipped_table.setItem(row_idx, 1, path_item)
                self.skipped_table.setItem(row_idx, 2, reason_item)
                self.skipped_table.setItem(row_idx, 3, time_item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load skipped files: {e}")

    def _on_undo_backup(self, action_id: int) -> None:
        """Trigger undo logic for backup moves."""
        confirm = QMessageBox.question(
            self,
            "Confirm Undo",
            f"Are you sure you want to restore the backup items from batch ID {action_id} to their original locations?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        manager = ActionManager(self.connection)
        try:
            results = manager.undo_backup_action(action_id)
            
            success_count = sum(1 for val in results.values() if val == "undone")
            fail_count = len(results) - success_count

            summary = f"Undo operations completed.\nSuccessfully restored: {success_count} files."
            if fail_count > 0:
                summary += f"\nFailed: {fail_count} files (check details)."

            QMessageBox.information(self, "Undo Action Summary", summary)
            
            # Reload views
            self.reload_view()
            self.main_window.dashboard_tab.reload_view()
            self.main_window.exact_duplicates_tab.reload_view()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Undo execution failed: {e}")
