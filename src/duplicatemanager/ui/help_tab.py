"""Help & Guide tab widget for DuplicateManager GUI.

Provides a comprehensive, scrollable user guide written in simple language
for non-technical users. Covers getting started, how the app works, tab-by-tab
instructions, safety features, a glossary, and FAQ.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QPushButton, QFrame,
)
from PySide6.QtCore import Qt

from duplicatemanager.ui.help_content import (
    HELP_GETTING_STARTED,
    HELP_HOW_IT_WORKS,
    HELP_DASHBOARD,
    HELP_FOLDERS,
    HELP_EXACT_DUPLICATES,
    HELP_SIMILAR_MEDIA,
    HELP_HISTORY,
    HELP_SETTINGS,
    HELP_SAFETY,
    HELP_GLOSSARY,
    HELP_FAQ,
)


class HelpTab(QWidget):
    """Provides a full in-app user guide with sections and navigation."""

    SECTIONS = [
        ("🚀 Getting Started", HELP_GETTING_STARTED),
        ("🔧 How It Works", HELP_HOW_IT_WORKS),
        ("📊 Dashboard", HELP_DASHBOARD),
        ("📁 Folders", HELP_FOLDERS),
        ("🔍 Exact Duplicates", HELP_EXACT_DUPLICATES),
        ("🖼️ Similar Media", HELP_SIMILAR_MEDIA),
        ("📋 History", HELP_HISTORY),
        ("⚙️ Settings", HELP_SETTINGS),
        ("🛡️ Safety Features", HELP_SAFETY),
        ("📖 Glossary", HELP_GLOSSARY),
        ("❓ FAQ", HELP_FAQ),
    ]

    def __init__(self, main_window) -> None:
        super().__init__()
        self.main_window = main_window
        self._current_section = 0
        self._init_ui()
        self._show_section(0)

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Left sidebar: section navigation ──
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet(
            "QFrame { background: #141414; border-right: 1px solid #2d2d2d; }"
        )
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 16, 8, 16)
        sidebar_layout.setSpacing(4)

        sidebar_title = QLabel("📚 User Guide")
        sidebar_title.setStyleSheet(
            "font-size: 15px; font-weight: bold; color: #ffffff; padding: 8px 8px 16px 8px;"
        )
        sidebar_layout.addWidget(sidebar_title)

        self._nav_buttons: list[QPushButton] = []
        for idx, (title, _) in enumerate(self.SECTIONS):
            btn = QPushButton(title)
            btn.setStyleSheet(
                """
                QPushButton {
                    text-align: left;
                    padding: 10px 12px;
                    border: none;
                    border-radius: 6px;
                    font-size: 12px;
                    color: #bbbbbb;
                    background: transparent;
                }
                QPushButton:hover {
                    background: #222222;
                    color: #ffffff;
                }
                """
            )
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, i=idx: self._show_section(i))
            sidebar_layout.addWidget(btn)
            self._nav_buttons.append(btn)

        sidebar_layout.addStretch()

        # Version label at bottom
        version_lbl = QLabel("DuplicateManager v0.1.0")
        version_lbl.setStyleSheet(
            "color: #555555; font-size: 10px; padding: 8px;"
        )
        sidebar_layout.addWidget(version_lbl)

        layout.addWidget(sidebar)

        # ── Right content area: scrollable help content ──
        content_frame = QFrame()
        content_frame.setStyleSheet("QFrame { background: #181818; }")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet(
            "QScrollArea { border: none; background: #181818; }"
        )

        self.content_widget = QWidget()
        self.content_inner_layout = QVBoxLayout(self.content_widget)
        self.content_inner_layout.setContentsMargins(32, 24, 32, 24)

        self.content_label = QLabel()
        self.content_label.setWordWrap(True)
        self.content_label.setTextFormat(Qt.RichText)
        self.content_label.setAlignment(Qt.AlignTop)
        self.content_label.setStyleSheet(
            """
            QLabel {
                font-size: 13px;
                line-height: 1.7;
                color: #d0d0d0;
            }
            """
        )
        self.content_inner_layout.addWidget(self.content_label)
        self.content_inner_layout.addStretch()

        self.scroll.setWidget(self.content_widget)
        content_layout.addWidget(self.scroll)

        layout.addWidget(content_frame)

    def _show_section(self, index: int) -> None:
        """Display the selected help section and highlight its nav button."""
        self._current_section = index
        _, content = self.SECTIONS[index]
        self.content_label.setText(content)

        # Scroll to top
        self.scroll.verticalScrollBar().setValue(0)

        # Update nav button highlighting
        for i, btn in enumerate(self._nav_buttons):
            if i == index:
                btn.setStyleSheet(
                    """
                    QPushButton {
                        text-align: left;
                        padding: 10px 12px;
                        border: none;
                        border-radius: 6px;
                        font-size: 12px;
                        color: #ffffff;
                        background: #6200ea;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background: #7c4dff;
                    }
                    """
                )
            else:
                btn.setStyleSheet(
                    """
                    QPushButton {
                        text-align: left;
                        padding: 10px 12px;
                        border: none;
                        border-radius: 6px;
                        font-size: 12px;
                        color: #bbbbbb;
                        background: transparent;
                    }
                    QPushButton:hover {
                        background: #222222;
                        color: #ffffff;
                    }
                    """
                )

    def reload_view(self) -> None:
        """No-op; help content is static."""
        pass
