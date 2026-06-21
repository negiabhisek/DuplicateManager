"""Premium dark mode style definitions for DuplicateManager GUI."""

DARK_THEME_STYLE = """
/* General Application Style */
QWidget {
    background-color: #121212;
    color: #e0e0e0;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #1e1e1e;
    width: 10px;
    margin: 0px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #444444;
    min-height: 20px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #6200ea;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}

QScrollBar:horizontal {
    border: none;
    background: #1e1e1e;
    height: 10px;
    margin: 0px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #444444;
    min-width: 20px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #6200ea;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    border: none;
    background: none;
}

/* Tabs Navigation Styling */
QTabWidget::pane {
    border: 1px solid #2d2d2d;
    background: #181818;
    border-radius: 8px;
    top: -1px;
}

QTabBar::tab {
    background: #1e1e1e;
    color: #aaaaaa;
    border: 1px solid #2d2d2d;
    padding: 10px 20px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: bold;
}

QTabBar::tab:hover {
    background: #282828;
    color: #ffffff;
}

QTabBar::tab:selected {
    background: #6200ea;
    color: #ffffff;
    border-color: #6200ea;
}

/* Cards & Frames */
QFrame#card {
    background-color: #1e1e1e;
    border: 1px solid #2d2d2d;
    border-radius: 8px;
    padding: 12px;
}

QGroupBox {
    border: 1px solid #2d2d2d;
    border-radius: 8px;
    margin-top: 1.5em;
    padding: 12px;
    font-weight: bold;
    color: #ffffff;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
}

/* Buttons */
QPushButton {
    background-color: #1e1e1e;
    color: #ffffff;
    border: 1px solid #3d3d3d;
    padding: 8px 16px;
    border-radius: 6px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #282828;
    border-color: #555555;
}

QPushButton:pressed {
    background-color: #1a1a1a;
}

QPushButton#accentBtn {
    background-color: #6200ea;
    border: 1px solid #6200ea;
}

QPushButton#accentBtn:hover {
    background-color: #7c4dff;
    border-color: #7c4dff;
}

QPushButton#accentBtn:pressed {
    background-color: #3700b3;
}

QPushButton#dangerBtn {
    background-color: #cf6679;
    border: 1px solid #cf6679;
    color: #121212;
}

QPushButton#dangerBtn:hover {
    background-color: #e38294;
    border-color: #e38294;
}

QPushButton#dangerBtn:pressed {
    background-color: #b00020;
    color: #ffffff;
}

/* Inputs */
QLineEdit, QSpinBox, QComboBox {
    background-color: #1e1e1e;
    border: 1px solid #2d2d2d;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e0e0e0;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border-color: #6200ea;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox::down-arrow {
    image: none; /* Let Qt render default arrow or use styling */
}

/* Tables styling */
QTableWidget {
    background-color: #181818;
    border: 1px solid #2d2d2d;
    border-radius: 6px;
    gridline-color: #252525;
}

QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #252525;
}

QTableWidget::item:selected {
    background-color: #281a3d;
    color: #ffffff;
}

QHeaderView::section {
    background-color: #1e1e1e;
    color: #aaaaaa;
    padding: 8px;
    border: none;
    border-bottom: 2px solid #2d2d2d;
    font-weight: bold;
}

/* Progress Bars */
QProgressBar {
    border: 1px solid #2d2d2d;
    border-radius: 6px;
    background-color: #1e1e1e;
    text-align: center;
    font-weight: bold;
}

QProgressBar::chunk {
    background-color: #6200ea;
    border-radius: 5px;
}

/* Labels */
QLabel#headerTitle {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
}

QLabel#warningLabel {
    color: #ffb74d;
    font-weight: bold;
}

QLabel#errorLabel {
    color: #ff8a80;
    font-weight: bold;
}

/* Help Button */
QPushButton#helpBtn {
    background-color: #6200ea;
    color: #ffffff;
    border: none;
    border-radius: 14px;
    font-size: 14px;
    font-weight: bold;
    min-width: 28px;
    max-width: 28px;
    min-height: 28px;
    max-height: 28px;
    padding: 0px;
}

QPushButton#helpBtn:hover {
    background-color: #7c4dff;
}

QPushButton#helpBtn:pressed {
    background-color: #3700b3;
}
"""
