"""File action execution layer with safety checks and backup undo support.

US-010 and US-011 implementation.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
from pathlib import Path
from typing import Sequence
from send2trash import send2trash

from duplicatemanager.core.filesystem import canonicalize_path
from duplicatemanager.core.exact_duplicates import ExactGroupingEngine, ExactDuplicateFile
from duplicatemanager.persistence import (
    create_action,
    add_action_item,
    update_action_item_status,
    complete_action,
)


class ActionValidationError(Exception):
    """Raised when action pre-flight validation checks fail."""
    pass


class ActionManager:
    """Validates and executes file operations (backup, trash, permanent delete) with safety checks."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def _get_file_info_and_folders(self) -> tuple[dict[str, dict], list[dict]]:
        """Retrieve files and folder configs from the database for prefix mapping."""
        # 1. Load folder configurations
        folders_cursor = self.connection.execute(
            "SELECT path, role, is_protected, priority, custom_group FROM folders"
        )
        folders = [dict(row) for row in folders_cursor.fetchall()]

        # 2. Load file records
        files_cursor = self.connection.execute(
            "SELECT id, canonical_path, display_path, size_bytes, mtime_ns, ctime_ns FROM files WHERE is_missing = 0"
        )
        files = {row["canonical_path"]: dict(row) for row in files_cursor.fetchall()}
        return files, folders

    def _map_path_to_folder(self, canonical_path: str, folders: list[dict]) -> dict | None:
        """Find the longest prefix matching folder configuration for a path."""
        best_match: dict | None = None
        best_match_len = -1

        for folder in folders:
            folder_canon = folder["path"]
            if canonical_path == folder_canon:
                match = True
            else:
                excl_stripped = folder_canon.rstrip(os.sep).rstrip("/")
                match = canonical_path.startswith(excl_stripped + os.sep) or canonical_path.startswith(excl_stripped + "/")

            if match:
                folder_len = len(folder_canon)
                if folder_len > best_match_len:
                    best_match = folder
                    best_match_len = folder_len

        return best_match

    def get_action_batch_summary(self, actions_list: list[dict]) -> dict:
        """Compute a summary of the action batch for user confirmation.

        actions_list: list of dicts with {"path": str, "action_type": str}
        """
        files_db, folders_db = self._get_file_info_and_folders()
        
        affected_groups = set()
        total_size = 0
        file_count = 0
        action_types = set()

        # Generate grouping engine to check which groups these files belong to
        grouping_engine = ExactGroupingEngine(self.connection)
        groups = grouping_engine.get_duplicate_groups()

        path_to_group_hash = {}
        for group in groups:
            for f in group.all_files:
                path_to_group_hash[f.canonical_path] = group.full_hash

        for action in actions_list:
            raw_path = action["path"]
            canon_path = canonicalize_path(raw_path)
            action_type = action["action_type"]

            action_types.add(action_type)
            file_info = files_db.get(canon_path)
            if file_info:
                file_count += 1
                total_size += file_info["size_bytes"]
                group_hash = path_to_group_hash.get(canon_path)
                if group_hash:
                    affected_groups.add(group_hash)

        return {
            "file_count": file_count,
            "total_size": total_size,
            "group_count": len(affected_groups),
            "action_types": list(action_types),
        }

    def validate_action_batch(
        self,
        actions_list: list[dict],
        backup_root: str | Path | None = None,
        allow_protected_deletion: bool = False,
        override_protected_paths: set[str] | None = None,
    ) -> None:
        """Perform pre-flight safety checks. Raises ActionValidationError on failure."""
        if not actions_list:
            return

        files_db, folders_db = self._get_file_info_and_folders()
        override_paths = override_protected_paths or set()

        # 1. Existence and modification checks
        backup_size = 0
        paths_to_remove = set()

        for action in actions_list:
            raw_path = action["path"]
            canon_path = canonicalize_path(raw_path)
            action_type = action["action_type"]
            paths_to_remove.add(canon_path)

            # Check if file exists in DB
            db_file = files_db.get(canon_path)
            if not db_file:
                raise ActionValidationError(f"File not found in index: {raw_path}")

            # Check if file exists on disk
            disk_path = Path(raw_path)
            if not disk_path.exists():
                raise ActionValidationError(f"File missing on disk: {raw_path}")

            # Check size and mtime modifications
            try:
                stat_result = disk_path.stat()
            except OSError as e:
                raise ActionValidationError(f"Cannot read file stat for {raw_path}: {e}")

            if stat_result.st_size != db_file["size_bytes"]:
                raise ActionValidationError(f"File size changed since index: {raw_path}")

            if db_file["mtime_ns"] is not None:
                mtime_diff = abs(stat_result.st_mtime_ns - db_file["mtime_ns"])
                if mtime_diff > 2_000_000_000:  # 2 seconds tolerance
                    raise ActionValidationError(f"File modified since index: {raw_path}")

            # Map to folder configuration to check protection
            folder_cfg = self._map_path_to_folder(canon_path, folders_db)
            is_protected = folder_cfg["is_protected"] if folder_cfg else False

            if is_protected and action_type in ("trash", "delete"):
                if not allow_protected_deletion and canon_path not in override_paths:
                    raise ActionValidationError(f"Cannot delete/trash file from protected folder: {raw_path}")

            if action_type == "backup":
                backup_size += db_file["size_bytes"]

        # 2. Keeper invariant check: Must not leave any group with zero keepers
        grouping_engine = ExactGroupingEngine(self.connection)
        groups = grouping_engine.get_duplicate_groups()

        for group in groups:
            group_paths = {f.canonical_path for f in group.all_files}
            removed_in_group = group_paths & paths_to_remove
            if len(removed_in_group) == len(group_paths):
                raise ActionValidationError(
                    f"Action would leave duplicate group with zero keepers: {next(iter(group_paths))}"
                )

        # 3. Disk space check for backup
        if backup_size > 0:
            if not backup_root:
                raise ActionValidationError("Backup root is not configured for backup actions.")
            
            backup_root_path = Path(backup_root)
            backup_root_path.mkdir(parents=True, exist_ok=True)
            
            try:
                usage = shutil.disk_usage(backup_root_path)
            except OSError as e:
                raise ActionValidationError(f"Failed to check disk space at backup root: {e}")

            if backup_size > usage.free:
                raise ActionValidationError(
                    f"Insufficient disk space. Needed {backup_size} bytes, free {usage.free} bytes."
                )

    def execute_action_batch(
        self,
        actions_list: list[dict],
        backup_root: str | Path | None = None,
        allow_protected_deletion: bool = False,
        override_protected_paths: set[str] | None = None,
    ) -> int:
        """Validate and execute a batch of actions. Returns the created batch action ID."""
        # 1. Run validations
        self.validate_action_batch(
            actions_list,
            backup_root=backup_root,
            allow_protected_deletion=allow_protected_deletion,
            override_protected_paths=override_protected_paths,
        )

        files_db, folders_db = self._get_file_info_and_folders()

        # Group actions by duplicate group to manage failures cleanly
        grouping_engine = ExactGroupingEngine(self.connection)
        groups = grouping_engine.get_duplicate_groups()

        path_to_group_hash = {}
        for group in groups:
            for f in group.all_files:
                path_to_group_hash[f.canonical_path] = group.full_hash

        # Track failed group hashes
        failed_groups: set[str] = set()

        # Write execution records inside a transaction block
        with self.connection:
            batch_action_type = "mixed" if len({a["action_type"] for a in actions_list}) > 1 else actions_list[0]["action_type"]
            action_id = create_action(self.connection, batch_action_type)

            for action in actions_list:
                raw_path = action["path"]
                canon_path = canonicalize_path(raw_path)
                action_type = action["action_type"]

                file_record = files_db.get(canon_path)
                file_id = file_record["id"] if file_record else None
                group_hash = path_to_group_hash.get(canon_path)

                # Skip processing this group if it has already encountered a backup failure
                if group_hash and group_hash in failed_groups:
                    add_action_item(
                        self.connection,
                        action_id,
                        file_id,
                        canon_path,
                        None,
                        action_type,
                        "failed",
                        "Cancelled due to prior backup failure in duplicate group."
                    )
                    continue

                item_id = add_action_item(
                    self.connection,
                    action_id,
                    file_id,
                    canon_path,
                    None,
                    action_type,
                    "pending",
                )

                try:
                    target_backup_path = None
                    if action_type == "backup":
                        if not backup_root:
                            raise ValueError("Backup root not set")
                        
                        folder_cfg = self._map_path_to_folder(canon_path, folders_db)
                        parent_folder = folder_cfg["path"] if folder_cfg else None

                        if parent_folder:
                            # Compute relative path structure
                            rel_path = os.path.relpath(canon_path, parent_folder)
                            target_backup_path = os.path.join(backup_root, rel_path)
                        else:
                            target_backup_path = os.path.join(backup_root, os.path.basename(canon_path))

                        # Save target backup path to action details
                        self.connection.execute(
                            "UPDATE action_items SET backup_path = ? WHERE id = ?",
                            (canonicalize_path(target_backup_path), item_id),
                        )

                        # Move file
                        target_dir = os.path.dirname(target_backup_path)
                        os.makedirs(target_dir, exist_ok=True)
                        shutil.move(canon_path, target_backup_path)

                    elif action_type == "trash":
                        send2trash(canon_path)

                    elif action_type == "delete":
                        os.remove(canon_path)

                    else:
                        raise ValueError(f"Unsupported action type: {action_type}")

                    # Mark success
                    update_action_item_status(self.connection, item_id, "completed")
                    # Update file status to missing so the scanner/index marks it missing
                    self.connection.execute(
                        "UPDATE files SET is_missing = 1 WHERE id = ?", (file_id,)
                    )

                except Exception as exc:
                    err_msg = str(exc)
                    update_action_item_status(self.connection, item_id, "failed", err_msg)
                    
                    if action_type == "backup" and group_hash:
                        failed_groups.add(group_hash)
            
            has_failures = bool(failed_groups)
            complete_action(self.connection, action_id, "failed" if has_failures else "completed")

        return action_id

    def undo_backup_action(self, action_id: int) -> dict[str, str]:
        """Undo completed backup items in a batch action. Returns details of success/failures."""
        cursor = self.connection.execute(
            """
            SELECT id, file_id, original_path, backup_path
            FROM action_items
            WHERE action_id = ? AND action_type = 'backup' AND status = 'completed'
            """,
            (action_id,),
        )
        items = cursor.fetchall()

        results = {}
        with self.connection:
            for item in items:
                item_id = item["id"]
                file_id = item["file_id"]
                original_path = item["original_path"]
                backup_path = item["backup_path"]

                if not backup_path or not os.path.exists(backup_path):
                    results[original_path] = "failed: backup file missing"
                    update_action_item_status(
                        self.connection,
                        item_id,
                        "failed",
                        "Undo failed: backup file missing from destination.",
                    )
                    continue

                try:
                    original_dir = os.path.dirname(original_path)
                    os.makedirs(original_dir, exist_ok=True)
                    shutil.move(backup_path, original_path)

                    update_action_item_status(self.connection, item_id, "undone")
                    self.connection.execute(
                        "UPDATE files SET is_missing = 0 WHERE id = ?", (file_id,)
                    )
                    results[original_path] = "undone"

                except Exception as exc:
                    results[original_path] = f"failed: {exc}"
                    update_action_item_status(
                        self.connection,
                        item_id,
                        "failed",
                        f"Undo failed: {exc}",
                    )

        return results
