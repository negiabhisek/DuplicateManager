"""Shared UI helper utilities for DuplicateManager GUI.

Contains common formatting functions, reusable dialog helpers, and
contextual help popup triggers used across multiple tabs.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QMessageBox, QLineEdit, QScrollArea, QWidget, QFrame,
)
from PySide6.QtCore import Qt


def format_bytes(size_bytes: int) -> str:
    """Format raw byte counts to human-readable strings."""
    if size_bytes < 1024:
        return f"{size_bytes} Bytes"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def confirm_permanent_delete(parent, file_count: int, total_size: int) -> bool:
    """Show a high-friction permanent delete confirmation dialog.

    Returns True only if the user types DELETE and confirms.
    REQ-SAFE-010: Permanent delete confirmation must require extra friction.
    """
    dialog = QDialog(parent)
    dialog.setWindowTitle("⚠️ Permanent Delete — This Cannot Be Undone")
    dialog.setMinimumWidth(480)
    dialog.setStyleSheet("""
        QDialog { background-color: #1a1a1a; }
        QLabel { color: #e0e0e0; }
    """)

    layout = QVBoxLayout(dialog)
    layout.setSpacing(12)
    layout.setContentsMargins(20, 20, 20, 20)

    # Warning icon and message
    warning_lbl = QLabel(
        "⚠️ <b>PERMANENT DELETE</b><br><br>"
        "You are about to <b>permanently delete</b> files from your computer. "
        "These files will <b>NOT</b> go to the Recycle Bin or Trash. "
        "Once deleted, they <b>cannot be recovered</b>."
    )
    warning_lbl.setWordWrap(True)
    warning_lbl.setStyleSheet("color: #ff6b6b; font-size: 14px; padding: 8px;")
    layout.addWidget(warning_lbl)

    # Summary
    summary_lbl = QLabel(
        f"<b>Files to delete:</b> {file_count}<br>"
        f"<b>Total size:</b> {format_bytes(total_size)}"
    )
    summary_lbl.setStyleSheet("color: #ffffff; font-size: 13px; padding: 4px 8px;")
    layout.addWidget(summary_lbl)

    # Type DELETE instruction
    instruction_lbl = QLabel(
        'To confirm, type <b style="color: #ff6b6b;">DELETE</b> in the box below:'
    )
    instruction_lbl.setStyleSheet("color: #cccccc; font-size: 13px; padding: 4px 8px;")
    layout.addWidget(instruction_lbl)

    confirm_input = QLineEdit()
    confirm_input.setPlaceholderText('Type DELETE here...')
    confirm_input.setStyleSheet(
        "font-size: 14px; padding: 8px; background: #2a2a2a; "
        "border: 2px solid #cf6679; border-radius: 6px; color: #ffffff;"
    )
    layout.addWidget(confirm_input)

    # Buttons
    btn_layout = QHBoxLayout()
    cancel_btn = QPushButton("Cancel — Keep My Files")
    cancel_btn.setStyleSheet(
        "padding: 10px 20px; font-weight: bold; font-size: 13px; "
        "background: #2d2d2d; color: #ffffff; border: 1px solid #555; border-radius: 6px;"
    )
    cancel_btn.clicked.connect(dialog.reject)
    btn_layout.addWidget(cancel_btn)

    delete_btn = QPushButton("I Understand — Delete Permanently")
    delete_btn.setEnabled(False)
    delete_btn.setStyleSheet(
        "padding: 10px 20px; font-weight: bold; font-size: 13px; "
        "background: #cf6679; color: #121212; border: 1px solid #cf6679; border-radius: 6px;"
    )
    delete_btn.clicked.connect(dialog.accept)
    btn_layout.addWidget(delete_btn)

    # Only enable delete button when user types exactly "DELETE"
    def on_text_changed(text: str):
        delete_btn.setEnabled(text.strip().upper() == "DELETE")

    confirm_input.textChanged.connect(on_text_changed)

    layout.addLayout(btn_layout)

    return dialog.exec() == QDialog.Accepted


def show_action_confirmation(
    parent,
    action_type: str,
    file_count: int,
    total_size: int,
    group_count: int,
) -> bool:
    """Show a detailed bulk action confirmation dialog (REQ-SAFE-011).

    Displays affected file count, total size, group count, and action type.
    Returns True if the user confirms.
    """
    action_labels = {
        "backup": ("Move to Backup", "backed up (moved)"),
        "trash": ("Send to Trash", "sent to the Recycle Bin / Trash"),
        "delete": ("Permanent Delete", "permanently deleted"),
    }
    title, verb = action_labels.get(action_type, (action_type.capitalize(), action_type))

    summary_text = (
        f"<b>Action:</b> {title}<br>"
        f"<b>Files affected:</b> {file_count}<br>"
        f"<b>Total size:</b> {format_bytes(total_size)}<br>"
        f"<b>Duplicate groups affected:</b> {group_count}<br><br>"
        f"The selected files will be <b>{verb}</b>. "
        f"At least one copy from each group will always be kept safe."
    )

    result = QMessageBox.question(
        parent,
        f"Confirm {title}",
        summary_text,
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No,
    )
    return result == QMessageBox.Yes


def show_contextual_help(parent, title: str, content: str) -> None:
    """Show a scrollable contextual help dialog with formatted content."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(f"ℹ️ Help — {title}")
    dialog.setMinimumSize(520, 420)
    dialog.setStyleSheet("""
        QDialog { background-color: #181818; }
        QLabel { color: #e0e0e0; }
    """)

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(0, 0, 0, 12)

    # Header
    header = QLabel(f"  ℹ️  {title}")
    header.setStyleSheet(
        "font-size: 16px; font-weight: bold; color: #ffffff; "
        "background: #6200ea; padding: 14px 16px; border: none;"
    )
    layout.addWidget(header)

    # Scrollable content area
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setStyleSheet(
        "QScrollArea { border: none; background: #181818; }"
    )

    content_widget = QWidget()
    content_layout = QVBoxLayout(content_widget)
    content_layout.setContentsMargins(20, 16, 20, 16)

    content_label = QLabel(content)
    content_label.setWordWrap(True)
    content_label.setTextFormat(Qt.RichText)
    content_label.setStyleSheet(
        "font-size: 13px; line-height: 1.6; color: #d0d0d0;"
    )
    content_layout.addWidget(content_label)
    content_layout.addStretch()

    scroll.setWidget(content_widget)
    layout.addWidget(scroll)

    # Close button
    btn_layout = QHBoxLayout()
    btn_layout.setContentsMargins(16, 0, 16, 0)
    btn_layout.addStretch()
    close_btn = QPushButton("Got It")
    close_btn.setStyleSheet(
        "padding: 8px 24px; font-weight: bold; "
        "background: #6200ea; color: #ffffff; border: none; border-radius: 6px;"
    )
    close_btn.clicked.connect(dialog.accept)
    btn_layout.addWidget(close_btn)
    layout.addLayout(btn_layout)

    dialog.exec()


def create_help_button(parent, title: str, content: str) -> QPushButton:
    """Create a small circular '?' help button that opens contextual help."""
    btn = QPushButton("?")
    btn.setFixedSize(28, 28)
    btn.setToolTip(f"Help — {title}")
    btn.setObjectName("helpBtn")
    btn.clicked.connect(lambda: show_contextual_help(parent, title, content))
    return btn
