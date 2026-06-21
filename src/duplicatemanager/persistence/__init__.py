"""SQLite persistence bootstrap and query operations for DuplicateManager."""

from .database import (
    CURRENT_SCHEMA_VERSION,
    DatabaseBootstrapResult,
    FolderRecord,
    Migration,
    initialize_database,
)
from .operations import (
    create_scan_session,
    complete_scan_session,
    upsert_file_record,
    mark_unseen_files_missing,
    insert_skipped_file,
    add_folder_config,
    get_folder_configs,
    remove_folder_config,
    create_action,
    add_action_item,
    update_action_item_status,
    complete_action,
)

__all__ = [
    "CURRENT_SCHEMA_VERSION",
    "DatabaseBootstrapResult",
    "FolderRecord",
    "Migration",
    "initialize_database",
    "create_scan_session",
    "complete_scan_session",
    "upsert_file_record",
    "mark_unseen_files_missing",
    "insert_skipped_file",
    "add_folder_config",
    "get_folder_configs",
    "remove_folder_config",
    "create_action",
    "add_action_item",
    "update_action_item_status",
    "complete_action",
]
