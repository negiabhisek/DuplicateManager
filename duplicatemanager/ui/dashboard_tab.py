"""Dashboard view tab widget for DuplicateManager GUI."""

from __future__ import annotations

from datetime import datetime
import os
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QProgressBar, QFileDialog, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QThread, Signal

from duplicatemanager.core.filesystem import canonicalize_path
from duplicatemanager.core.scanner import scan_directory, ScanError
from duplicatemanager.core.indexer import ExactIndexer
from duplicatemanager.core.exact_duplicates import ExactGroupingEngine
from duplicatemanager.core.similar_media import SimilarIndexer
from duplicatemanager.persistence.operations import (
    create_scan_session, complete_scan_session, upsert_file_record,
    mark_unseen_files_missing, insert_skipped_file, add_folder_config
)
from duplicatemanager.ui.ui_helpers import format_bytes, create_help_button
from duplicatemanager.ui.help_content import HELP_DASHBOARD


class ScanWorker(QThread):
    """Background worker executing the filesystem scanning and indexing pipeline."""

    progress_signal = Signal(str, str, int, int)  # phase, current_file, processed, total
    finished_signal = Signal(bool, str)          # success, message

    def __init__(self, db_path: str, settings=None, follow_links: bool = False) -> None:
        super().__init__()
        self.db_path = db_path
        self.settings = settings
        self.follow_links = follow_links
        self.is_cancelled = False
        self.is_paused = False

    def cancel(self) -> None:
        """Set cancellation flag to abort the indexing threads."""
        self.is_cancelled = True

    def pause(self) -> None:
        """Pause execution."""
        self.is_paused = True

    def resume(self) -> None:
        """Resume execution."""
        self.is_paused = False

    def run(self) -> None:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL;")

        try:
            # 1. Fetch folder configurations
            cursor = connection.execute("SELECT path, role, is_excluded FROM folders")
            folders = cursor.fetchall()
            active_folders = [r["path"] for r in folders if not r["is_excluded"]]
            exclude_paths = [r["path"] for r in folders if r["is_excluded"]]

            if not active_folders:
                self.finished_signal.emit(False, "No active folders to scan.")
                connection.close()
                return

            # Create scan session
            session_id = create_scan_session(connection)
            connection.commit()

            # --- PHASE 1: SCANNING ---
            self.progress_signal.emit("Scanning", "Initializing...", 0, 0)
            scanned_count = 0

            for folder_path in active_folders:
                if self.is_cancelled:
                    break
                
                self.progress_signal.emit("Scanning", f"Scanning: {folder_path}", scanned_count, 0)
                
                # Perform directory traversal
                for item in scan_directory(
                    folder_path,
                    exclude_paths=exclude_paths,
                    follow_links=self.follow_links,
                ):
                    while self.is_paused:
                        if self.is_cancelled:
                            break
                        self.msleep(100)

                    if self.is_cancelled:
                        break

                    if isinstance(item, ScanError):
                        insert_skipped_file(connection, item.path, item.reason, session_id)
                    else:
                        upsert_file_record(connection, item, session_id)

                    scanned_count += 1
                    if scanned_count % 50 == 0:
                        self.progress_signal.emit("Scanning", item.display_path if not isinstance(item, ScanError) else item.path, scanned_count, 0)
                        connection.commit()

                if not self.is_cancelled:
                    mark_unseen_files_missing(connection, folder_path, session_id)
                    connection.commit()

            if self.is_cancelled:
                complete_scan_session(connection, session_id, status="cancelled")
                connection.commit()
                self.finished_signal.emit(False, "Scan cancelled by user.")
                connection.close()
                return

            worker_count = self.settings.worker_count if self.settings else 1
            throttle_delay = getattr(self.settings, "throttle_delay", 0.0) if self.settings else 0.0

            # --- PHASE 2: INDEXING ---
            self.progress_signal.emit("Indexing", "Preparing file hashes...", 0, 0)
            
            def indexer_progress(processed: int, total: int) -> bool:
                while self.is_paused:
                    if self.is_cancelled:
                        return False
                    self.msleep(100)
                if self.is_cancelled:
                    return False
                self.progress_signal.emit("Indexing", f"Hashing file {processed}/{total}", processed, total)
                return True

            indexer = ExactIndexer(connection, worker_count=worker_count, throttle_delay=throttle_delay)
            indexer.index(progress_callback=indexer_progress)
            connection.commit()

            if self.is_cancelled:
                complete_scan_session(connection, session_id, status="cancelled")
                connection.commit()
                self.finished_signal.emit(False, "Scan cancelled by user.")
                connection.close()
                return

            # --- PHASE 3: SIMILARITY INDEXING ---
            self.progress_signal.emit("Similarity Indexing", "Extracting image/video metadata and phashes...", 0, 0)
            
            def sim_indexer_progress(processed: int, total: int) -> bool:
                while self.is_paused:
                    if self.is_cancelled:
                        return False
                    self.msleep(100)
                if self.is_cancelled:
                    return False
                self.progress_signal.emit("Similarity Indexing", f"Processing metadata {processed}/{total}", processed, total)
                return True

            sim_indexer = SimilarIndexer(connection, worker_count=worker_count, throttle_delay=throttle_delay)
            sim_indexer.index_metadata_and_hashes(progress_callback=sim_indexer_progress)
            connection.commit()

            if self.is_cancelled:
                complete_scan_session(connection, session_id, status="cancelled")
                connection.commit()
                self.finished_signal.emit(False, "Scan cancelled by user.")
                connection.close()
                return

            self.progress_signal.emit("Similarity Matching", "Finding visual similarity candidates...", 0, 0)
            
            def sim_match_progress(processed: int, total: int) -> bool:
                while self.is_paused:
                    if self.is_cancelled:
                        return False
                    self.msleep(100)
                if self.is_cancelled:
                    return False
                self.progress_signal.emit("Similarity Matching", f"Comparing pairs {processed}/{total}", processed, total)
                return True

            sim_indexer.compute_similar_candidates(progress_callback=sim_match_progress)
            connection.commit()

            if self.is_cancelled:
                complete_scan_session(connection, session_id, status="cancelled")
                connection.commit()
                self.finished_signal.emit(False, "Scan cancelled by user.")
                connection.close()
                return

            # --- PHASE 4: GROUPING ---
            self.progress_signal.emit("Grouping", "Analyzing duplicate groupings...", 0, 0)
            grouping_engine = ExactGroupingEngine(connection)
            # Fetch groups just to ensure cache validation runs and database is clean
            _ = grouping_engine.get_duplicate_groups()

            # Mark scan session complete
            complete_scan_session(connection, session_id, status="completed")
            connection.commit()

            self.finished_signal.emit(True, "Scan completed successfully.")

        except Exception as e:
            self.finished_signal.emit(False, f"Scan encountered an error: {e}")
        finally:
            connection.close()


class DashboardTab(QWidget):
    """Provides summary dashboard statistics and scanning controls."""

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self.connection: sqlite3.Connection = main_window.db_connection
        self.worker: ScanWorker | None = None

        self._init_ui()
        self.reload_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # 1. Header
        header_layout = QHBoxLayout()
        header_title = QLabel("Dashboard")
        header_title.setObjectName("headerTitle")
        header_layout.addWidget(header_title)
        header_layout.addStretch()
        header_layout.addWidget(create_help_button(self, "Dashboard", HELP_DASHBOARD))
        layout.addLayout(header_layout)

        # 2. Stats Grid Card
        self.stats_card = QFrame()
        self.stats_card.setObjectName("card")
        stats_layout = QGridLayout(self.stats_card)
        stats_layout.setSpacing(12)

        self.stat_folders = QLabel("0")
        self.stat_files = QLabel("0")
        self.stat_dupes = QLabel("0")
        self.stat_saved = QLabel("0 Bytes")
        self.stat_last_scan = QLabel("Never")

        # Format stats layout
        def add_stat_row(row: int, title: str, label_widget: QLabel):
            title_lbl = QLabel(title)
            title_lbl.setStyleSheet("font-weight: bold; color: #aaaaaa;")
            label_widget.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
            stats_layout.addWidget(title_lbl, row, 0)
            stats_layout.addWidget(label_widget, row, 1)

        add_stat_row(0, "Configured Folders:", self.stat_folders)
        add_stat_row(1, "Total Files Indexed:", self.stat_files)
        add_stat_row(2, "Exact Duplicate Groups:", self.stat_dupes)
        add_stat_row(3, "Total Space Saved Estimate:", self.stat_saved)
        add_stat_row(4, "Last Scan Session:", self.stat_last_scan)

        layout.addWidget(self.stats_card)

        # 3. Progress Card
        self.progress_card = QFrame()
        self.progress_card.setObjectName("card")
        self.progress_card.setVisible(False)
        prog_layout = QVBoxLayout(self.progress_card)
        
        self.progress_phase = QLabel("Status: Idle")
        self.progress_phase.setStyleSheet("font-weight: bold;")
        prog_layout.addWidget(self.progress_phase)

        self.progress_file = QLabel("")
        self.progress_file.setWordWrap(True)
        self.progress_file.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        prog_layout.addWidget(self.progress_file)

        self.progress_bar = QProgressBar()
        prog_layout.addWidget(self.progress_bar)

        layout.addWidget(self.progress_card)

        # 4. Actions Row
        actions_layout = QHBoxLayout()
        
        self.scan_all_btn = QPushButton("Scan Configured Folders")
        self.scan_all_btn.setObjectName("accentBtn")
        self.scan_all_btn.clicked.connect(self._on_scan_all)
        actions_layout.addWidget(self.scan_all_btn)

        self.quick_scan_btn = QPushButton("Scan a Folder Now...")
        self.quick_scan_btn.clicked.connect(self._on_quick_scan)
        actions_layout.addWidget(self.quick_scan_btn)

        self.pause_btn = QPushButton("Pause Scan")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self._on_pause_toggle)
        actions_layout.addWidget(self.pause_btn)

        self.cancel_btn = QPushButton("Cancel Scan")
        self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._on_cancel)
        actions_layout.addWidget(self.cancel_btn)

        layout.addLayout(actions_layout)
        layout.addStretch()

    def reload_view(self) -> None:
        """Refresh summary indicators from active database queries."""
        try:
            # 1. Total Folders Count
            c1 = self.connection.execute("SELECT COUNT(*) FROM folders")
            folders_count = c1.fetchone()[0]
            self.stat_folders.setText(str(folders_count))

            # 2. Total Files
            c2 = self.connection.execute("SELECT COUNT(*) FROM files WHERE is_missing = 0")
            files_count = c2.fetchone()[0]
            self.stat_files.setText(str(files_count))

            # 3. Duplicate Groups (exact)
            c3 = self.connection.execute(
                """
                SELECT COUNT(*) FROM (
                    SELECT h.full_hash FROM files f
                    JOIN hashes h ON f.id = h.file_id
                    WHERE f.is_missing = 0 AND h.full_hash IS NOT NULL
                    GROUP BY h.full_hash
                    HAVING COUNT(*) > 1
                )
                """
            )
            dupe_groups_count = c3.fetchone()[0]
            self.stat_dupes.setText(str(dupe_groups_count))

            # 4. Total Space Saved (from completed action items)
            c4 = self.connection.execute(
                """
                SELECT SUM(f.size_bytes) FROM action_items ai
                JOIN files f ON ai.file_id = f.id
                WHERE ai.status = 'completed' AND ai.action_type IN ('delete', 'trash', 'backup')
                """
            )
            saved_size = c4.fetchone()[0] or 0
            self.stat_saved.setText(self._format_bytes(saved_size))

            # 5. Last Scan Session
            c5 = self.connection.execute(
                "SELECT completed_at, status FROM scan_sessions ORDER BY id DESC LIMIT 1"
            )
            last_scan = c5.fetchone()
            if last_scan:
                if last_scan[0]:
                    dt = datetime.fromisoformat(last_scan[0])
                    self.stat_last_scan.setText(f"{dt.strftime('%Y-%m-%d %H:%M:%S')} ({last_scan[1]})")
                else:
                    self.stat_last_scan.setText(f"Interrupted ({last_scan[1]})")
            else:
                self.stat_last_scan.setText("Never")

        except Exception as e:
            self.progress_phase.setText(f"Error loading dashboard: {e}")

    def _on_scan_all(self) -> None:
        """Launch background scan on all configured folders."""
        self._start_scan_worker()

    def _on_quick_scan(self) -> None:
        """Browse a directory, configure it as normal role, and launch scan."""
        selected_dir = QFileDialog.getExistingDirectory(self, "Select Folder to Scan Immediately")
        if not selected_dir:
            return
        
        try:
            canon = canonicalize_path(selected_dir)
            add_folder_config(self.connection, canon)
            self.connection.commit()
            
            # Start scan on all configured folders (including the newly added one)
            self._start_scan_worker()
        except Exception as e:
            self.progress_card.setVisible(True)
            self.progress_phase.setText(f"Quick Scan Error: {e}")

    def _start_scan_worker(self) -> None:
        """Initialize background thread scan workflow."""
        if self.worker and self.worker.isRunning():
            return

        self.progress_card.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress initially
        self.scan_all_btn.setEnabled(False)
        self.quick_scan_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText("Pause Scan")

        self.worker = ScanWorker(
            self.main_window.db_path,
            settings=self.main_window.settings,
            follow_links=False
        )
        self.worker.progress_signal.connect(self._on_worker_progress)
        self.worker.finished_signal.connect(self._on_worker_finished)
        self.worker.start()

    def _on_worker_progress(self, phase: str, file_path: str, processed: int, total: int) -> None:
        self.progress_phase.setText(f"Status: {phase}...")
        self.progress_file.setText(file_path)
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(processed)
        else:
            self.progress_bar.setRange(0, 0)  # Spinner mode

    def _on_worker_finished(self, success: bool, message: str) -> None:
        self.progress_phase.setText(message)
        self.progress_file.setText("")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100 if success else 0)

        # Reset button states
        self.scan_all_btn.setEnabled(True)
        self.quick_scan_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("Pause Scan")

        # Update statistics views
        self.reload_view()
        # Reload folders tab
        self.main_window.folders_tab.reload_view()
        # Reload duplicates tab
        self.main_window.exact_duplicates_tab.reload_view()
        # Reload similar media tab
        if hasattr(self.main_window, "similar_media_tab"):
            self.main_window.similar_media_tab.reload_view()
        # Reload history tab
        self.main_window.history_tab.reload_view()

    def _on_pause_toggle(self) -> None:
        """Toggle pause status of the background worker."""
        if self.worker:
            if self.worker.is_paused:
                self.worker.resume()
                self.pause_btn.setText("Pause Scan")
                self.progress_phase.setText("Status: Resuming...")
            else:
                self.worker.pause()
                self.pause_btn.setText("Resume Scan")
                self.progress_phase.setText("Status: Paused")

    def _on_cancel(self) -> None:
        if self.worker:
            self.progress_phase.setText("Cancelling scan...")
            self.worker.cancel()

    def _format_bytes(self, size_bytes: int) -> str:
        """Format raw byte counts to human-readable strings."""
        return format_bytes(size_bytes)
