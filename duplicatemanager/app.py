from __future__ import annotations

import sys


def main() -> int:
    """Run the CLI runner if arguments are supplied, or launch the PySide6 GUI."""
    if len(sys.argv) > 1:
        from duplicatemanager.core.cli import main as cli_main
        return cli_main(sys.argv[1:])

    from PySide6.QtWidgets import QApplication
    from duplicatemanager.ui import MainWindow
    from duplicatemanager.config import load_settings

    app = QApplication(sys.argv)
    settings = load_settings()
    
    window = MainWindow(settings)
    window.show()
    
    return app.exec()
