"""Main application window container for DuplicateManager GUI."""

from __future__ import annotations

from pathlib import Path
import sqlite3
from PySide6.QtWidgets import QMainWindow, QTabWidget, QVBoxLayout, QWidget, QLabel
from PySide6.QtCore import Qt

from duplicatemanager.config import AppSettings, build_settings
from duplicatemanager.persistence import initialize_database
from duplicatemanager.ui.style import DARK_THEME_STYLE
from duplicatemanager.ui.dashboard_tab import DashboardTab
from duplicatemanager.ui.folders_tab import FoldersTab
from duplicatemanager.ui.exact_duplicates_tab import ExactDuplicatesTab
from duplicatemanager.ui.similar_media_tab import SimilarMediaTab
from duplicatemanager.ui.history_tab import HistoryTab
from duplicatemanager.ui.settings_tab import SettingsTab
from duplicatemanager.ui.help_tab import HelpTab


class MainWindow(QMainWindow):
    """The main interface frame hosting navigation tabs and shared database connections."""

    def __init__(self, settings: AppSettings | None = None) -> None:
        super().__init__()
        self.settings = settings or build_settings()
        self.setWindowTitle("DuplicateManager")
        self.resize(1024, 768)
        self.setStyleSheet(DARK_THEME_STYLE)

        # 1. Initialize SQLite Database
        self.db_path = self.settings.database_path
        bootstrap = initialize_database(self.db_path)
        if not bootstrap.integrity_ok:
            raise RuntimeError(f"Database corrupt or failed to initialize at {self.db_path}")

        self.db_connection = sqlite3.connect(self.db_path)
        self.db_connection.row_factory = sqlite3.Row
        # Enable write-ahead logging (WAL) for better concurrent read/write handling
        self.db_connection.execute("PRAGMA journal_mode = WAL;")

        # 2. Main layout structures
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # Create tabs
        self.dashboard_tab = DashboardTab(self)
        self.folders_tab = FoldersTab(self)
        self.exact_duplicates_tab = ExactDuplicatesTab(self)
        self.similar_media_tab = SimilarMediaTab(self)
        self.history_tab = HistoryTab(self)
        self.settings_tab = SettingsTab(self)
        self.help_tab = HelpTab(self)

        self.tabs.addTab(self.dashboard_tab, "Dashboard")
        self.tabs.addTab(self.folders_tab, "Folders")
        self.tabs.addTab(self.exact_duplicates_tab, "Exact Duplicates")
        self.tabs.addTab(self.similar_media_tab, "Similar Media")
        self.tabs.addTab(self.history_tab, "History")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.addTab(self.help_tab, "Help & Guide")

        # Connect tab changes to reload data
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _on_tab_changed(self, index: int) -> None:
        """Trigger view updates when tabs are switched."""
        widget = self.tabs.widget(index)
        if hasattr(widget, "reload_view"):
            widget.reload_view()

    def closeEvent(self, event) -> None:
        """Gracefully release database resources on shutdown."""
        self.db_connection.close()
        event.accept()
