"""SQLite persistence operations for scan results.

US-005 database sync operations.
"""

from __future__ import annotations

from datetime import datetime, timezone
import os
import sqlite3

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from duplicatemanager.core.filesystem import FileIdentity


def create_scan_session(connection: sqlite3.Connection) -> int:
    """Create a new scan session in the database and return its ID."""
    started_at = datetime.now(timezone.utc).isoformat()
    cursor = connection.execute(
        "INSERT INTO scan_sessions (started_at, status) VALUES (?, ?)",
        (started_at, "pending"),
    )
    return cursor.lastrowid


def complete_scan_session(
    connection: sqlite3.Connection,
    session_id: int,
    status: str = "completed",
) -> None:
    """Complete a scan session and set its status and completion timestamp."""
    completed_at = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "UPDATE scan_sessions SET completed_at = ?, status = ? WHERE id = ?",
        (completed_at, status, session_id),
    )


def upsert_file_record(
    connection: sqlite3.Connection,
    identity: FileIdentity,
    scan_session_id: int,
) -> int:
    """Insert or update a FileIdentity record in the files table."""
    cursor = connection.execute(
        "SELECT id, size_bytes, mtime_ns, device_id, file_id FROM files WHERE canonical_path = ?",
        (identity.canonical_path,),
    )
    row = cursor.fetchone()
    if row:
        file_id = row["id"]
        old_size = row["size_bytes"]
        old_mtime = row["mtime_ns"]
        old_device = row["device_id"]
        old_file_id_fs = row["file_id"]

        cache_valid = True
        if old_size != identity.size_bytes:
            cache_valid = False
        elif (
            old_device is not None
            and old_file_id_fs is not None
            and identity.device_id is not None
            and identity.file_id is not None
            and not (old_device == 0 and old_file_id_fs == 0)
            and not (identity.device_id == 0 and identity.file_id == 0)
            and (old_device != identity.device_id or old_file_id_fs != identity.file_id)
        ):
            cache_valid = False
        else:
            if old_mtime is None or identity.mtime_ns is None:
                if old_mtime != identity.mtime_ns:
                    cache_valid = False
            else:
                mtime_diff = abs(old_mtime - identity.mtime_ns)
                if mtime_diff > 2_000_000_000:  # 2 seconds in nanoseconds
                    cache_valid = False

        if not cache_valid:
            connection.execute("DELETE FROM hashes WHERE file_id = ?", (file_id,))

        connection.execute(
            """
            UPDATE files
            SET display_path = ?,
                scan_session_id = ?,
                volume_id = ?,
                size_bytes = ?,
                mtime_ns = ?,
                ctime_ns = ?,
                device_id = ?,
                file_id = ?,
                is_symlink = ?,
                is_junction = ?,
                is_mount = ?,
                target_path = ?,
                is_missing = 0
            WHERE id = ?
            """,
            (
                identity.display_path,
                scan_session_id,
                identity.volume_id,
                identity.size_bytes,
                identity.mtime_ns,
                identity.ctime_ns,
                identity.device_id,
                identity.file_id,
                int(identity.is_symlink),
                int(identity.is_junction),
                int(identity.is_mount),
                identity.target_path,
                file_id,
            ),
        )
        return file_id
    else:
        cursor = connection.execute(
            """
            INSERT INTO files (
                canonical_path, display_path, scan_session_id, volume_id, size_bytes,
                mtime_ns, ctime_ns, device_id, file_id, is_symlink, is_junction,
                is_mount, target_path, is_missing
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                identity.canonical_path,
                identity.display_path,
                scan_session_id,
                identity.volume_id,
                identity.size_bytes,
                identity.mtime_ns,
                identity.ctime_ns,
                identity.device_id,
                identity.file_id,
                int(identity.is_symlink),
                int(identity.is_junction),
                int(identity.is_mount),
                identity.target_path,
            ),
        )
        return cursor.lastrowid


def mark_unseen_files_missing(
    connection: sqlite3.Connection,
    root_path: str,
    scan_session_id: int,
) -> int:
    """Mark all files under root_path that were not seen in current scan session as missing."""
    from duplicatemanager.core.filesystem import canonicalize_path
    root_canon = canonicalize_path(root_path)
    pattern = root_canon + os.path.sep + "%"
    cursor = connection.execute(
        """
        UPDATE files
        SET is_missing = 1
        WHERE (canonical_path = ? OR canonical_path LIKE ?)
          AND (scan_session_id IS NULL OR scan_session_id != ?)
          AND is_missing = 0
        """,
        (root_canon, pattern, scan_session_id),
    )
    return cursor.rowcount


def insert_skipped_file(
    connection: sqlite3.Connection,
    path: str,
    reason: str,
    scan_session_id: int | None = None,
) -> None:
    """Record a skipped file/error entry in the skipped_files table."""
    created_at = datetime.now(timezone.utc).isoformat()
    connection.execute(
        """
        INSERT INTO skipped_files (path, reason, created_at, scan_session_id)
        VALUES (?, ?, ?, ?)
        """,
        (path, reason, created_at, scan_session_id),
    )


def add_folder_config(
    connection: sqlite3.Connection,
    path: str,
    role: str = "normal",
    is_protected: bool = False,
    priority: int = 0,
    is_excluded: bool = False,
    custom_group: str | None = None,
) -> None:
    """Insert or replace folder configuration in folders table."""
    from duplicatemanager.core.filesystem import canonicalize_path
    canon = canonicalize_path(path)
    connection.execute(
        """
        INSERT OR REPLACE INTO folders (path, role, is_protected, priority, is_excluded, custom_group)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (canon, role, int(is_protected), priority, int(is_excluded), custom_group),
    )


def get_folder_configs(connection: sqlite3.Connection) -> list[dict]:
    """Retrieve all configured folders."""
    cursor = connection.execute(
        "SELECT path, role, is_protected, priority, is_excluded, custom_group FROM folders"
    )
    return [dict(row) for row in cursor.fetchall()]


def remove_folder_config(connection: sqlite3.Connection, path: str) -> None:
    """Remove a folder configuration."""
    from duplicatemanager.core.filesystem import canonicalize_path
    canon = canonicalize_path(path)
    connection.execute("DELETE FROM folders WHERE path = ?", (canon,))


def create_action(connection: sqlite3.Connection, action_type: str) -> int:
    """Create a new action in the database and return its ID."""
    created_at = datetime.now(timezone.utc).isoformat()
    cursor = connection.execute(
        "INSERT INTO actions (created_at, action_type, status) VALUES (?, ?, ?)",
        (created_at, action_type, "pending"),
    )
    return cursor.lastrowid


def add_action_item(
    connection: sqlite3.Connection,
    action_id: int,
    file_id: int | None,
    original_path: str,
    backup_path: str | None,
    action_type: str,
    status: str = "pending",
    error_message: str | None = None,
) -> int:
    """Insert a file-level action item record."""
    cursor = connection.execute(
        """
        INSERT INTO action_items (action_id, file_id, original_path, backup_path, action_type, status, error_message)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (action_id, file_id, original_path, backup_path, action_type, status, error_message),
    )
    return cursor.lastrowid


def update_action_item_status(
    connection: sqlite3.Connection,
    item_id: int,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update the status and error message of an action item."""
    connection.execute(
        "UPDATE action_items SET status = ?, error_message = ? WHERE id = ?",
        (status, error_message, item_id),
    )


def complete_action(connection: sqlite3.Connection, action_id: int, status: str = "completed") -> None:
    """Mark an action batch completed or failed."""
    connection.execute(
        "UPDATE actions SET status = ? WHERE id = ?",
        (status, action_id),
    )

