"""SQLite schema bootstrap, migration, and recovery helpers.

The persistence layer initializes a database, applies migrations exactly once,
detects corruption on startup, and recovers from migration failures by backing
up and rebuilding the database. US-004 extends the foundational schema with
path and filesystem identity metadata for future scan/index stories.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from contextlib import closing
import gc
import shutil
import sqlite3
import time
from typing import Callable, Sequence


CURRENT_SCHEMA_VERSION = 5


class MigrationExecutionError(RuntimeError):
    """Raised after a migration fails and the SQLite connection is closed."""

    def __init__(self, original_exception_name: str) -> None:
        super().__init__(f"Migration failed: {original_exception_name}")
        self.original_exception_name = original_exception_name


@dataclass(frozen=True)
class FolderRecord:
    """Minimal folder configuration preserved during rebuild recovery."""

    path: str
    role: str
    is_protected: bool
    priority: int
    is_excluded: bool
    custom_group: str | None = None


@dataclass(frozen=True)
class Migration:
    """A single ordered schema migration."""

    version: int
    name: str
    apply: Callable[[sqlite3.Connection], None]


@dataclass(frozen=True)
class DatabaseBootstrapResult:
    """Outcome summary for database initialization/recovery."""

    database_path: Path
    schema_version: int
    created: bool
    migrated: bool
    integrity_ok: bool
    rebuilt: bool
    backup_path: Path | None = None
    restored_folder_count: int = 0
    recovery_reason: str | None = None


def _migration_001(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS folders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT NOT NULL UNIQUE,
            role TEXT NOT NULL DEFAULT 'normal',
            is_protected INTEGER NOT NULL DEFAULT 0,
            priority INTEGER NOT NULL DEFAULT 0,
            is_excluded INTEGER NOT NULL DEFAULT 0,
            custom_group TEXT
        );

        CREATE TABLE IF NOT EXISTS scan_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT,
            completed_at TEXT,
            status TEXT NOT NULL DEFAULT 'pending'
        );

        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_path TEXT NOT NULL,
            display_path TEXT NOT NULL,
            scan_session_id INTEGER,
            FOREIGN KEY (scan_session_id) REFERENCES scan_sessions(id)
        );

        CREATE TABLE IF NOT EXISTS hashes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER NOT NULL,
            partial_hash TEXT,
            full_hash TEXT,
            FOREIGN KEY (file_id) REFERENCES files(id)
        );

        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            action_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
        );

        CREATE TABLE IF NOT EXISTS skipped_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT NOT NULL,
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )


def _migration_002(connection: sqlite3.Connection) -> None:
    """Add canonical file identity metadata columns to the files table."""

    _add_column_if_missing(connection, "files", "volume_id", "TEXT")
    _add_column_if_missing(connection, "files", "size_bytes", "INTEGER")
    _add_column_if_missing(connection, "files", "mtime_ns", "INTEGER")
    _add_column_if_missing(connection, "files", "ctime_ns", "INTEGER")
    _add_column_if_missing(connection, "files", "device_id", "INTEGER")
    _add_column_if_missing(connection, "files", "file_id", "INTEGER")


def _migration_003(connection: sqlite3.Connection) -> None:
    """Add link and missing metadata columns, skipped session tracing, and canonical path index."""

    _add_column_if_missing(connection, "files", "is_symlink", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(connection, "files", "is_junction", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(connection, "files", "is_mount", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(connection, "files", "target_path", "TEXT")
    _add_column_if_missing(connection, "files", "is_missing", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(connection, "skipped_files", "scan_session_id", "INTEGER")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_files_canonical ON files (canonical_path);")


def _migration_004(connection: sqlite3.Connection) -> None:
    """Create the action_items table to track file-level actions within a batch."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS action_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_id INTEGER NOT NULL,
            file_id INTEGER,
            original_path TEXT NOT NULL,
            backup_path TEXT,
            action_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            error_message TEXT,
            FOREIGN KEY (action_id) REFERENCES actions(id),
            FOREIGN KEY (file_id) REFERENCES files(id)
        );
        """
    )


def _migration_005(connection: sqlite3.Connection) -> None:
    """Add image/video metadata, perceptual hashes, and similar candidates table."""
    # Image metadata
    _add_column_if_missing(connection, "files", "width", "INTEGER")
    _add_column_if_missing(connection, "files", "height", "INTEGER")
    _add_column_if_missing(connection, "files", "exif_datetime", "TEXT")
    _add_column_if_missing(connection, "files", "camera_model", "TEXT")
    _add_column_if_missing(connection, "files", "orientation", "INTEGER")
    
    # Video metadata
    _add_column_if_missing(connection, "files", "duration_seconds", "REAL")
    _add_column_if_missing(connection, "files", "video_codec", "TEXT")
    _add_column_if_missing(connection, "files", "video_bitrate", "INTEGER")
    
    # Perceptual hashes
    _add_column_if_missing(connection, "files", "perceptual_hash", "TEXT")
    _add_column_if_missing(connection, "files", "video_frame_hashes", "TEXT")
    
    # Similar candidates table
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS similar_candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id_1 INTEGER NOT NULL,
            file_id_2 INTEGER NOT NULL,
            similarity_score REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'candidate',
            cluster_id INTEGER,
            FOREIGN KEY (file_id_1) REFERENCES files(id) ON DELETE CASCADE,
            FOREIGN KEY (file_id_2) REFERENCES files(id) ON DELETE CASCADE,
            UNIQUE(file_id_1, file_id_2)
        );
        CREATE INDEX IF NOT EXISTS idx_similar_candidates_file1 ON similar_candidates (file_id_1);
        CREATE INDEX IF NOT EXISTS idx_similar_candidates_file2 ON similar_candidates (file_id_2);
        """
    )


DEFAULT_MIGRATIONS: tuple[Migration, ...] = (
    Migration(version=1, name="foundational_schema", apply=_migration_001),
    Migration(version=2, name="file_identity_metadata", apply=_migration_002),
    Migration(version=3, name="link_and_missing_metadata", apply=_migration_003),
    Migration(version=4, name="action_items_schema", apply=_migration_004),
    Migration(version=5, name="media_metadata_and_similarity", apply=_migration_005),
)



def initialize_database(
    database_path: str | Path,
    *,
    migrations: Sequence[Migration] | None = None,
) -> DatabaseBootstrapResult:
    """Initialize, migrate, and recover a database as needed."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered_migrations = _validate_migrations(migrations or DEFAULT_MIGRATIONS)

    created = not path.exists()
    recovery_reason: str | None = None
    rebuilt = False
    backup_path: Path | None = None
    restored_folders: tuple[FolderRecord, ...] = ()

    try:
        integrity_ok = _check_integrity(path)
        if integrity_ok:
            restored_folders = _snapshot_folders(path)
        else:
            recovery_reason = "integrity_check_failed"
    except sqlite3.DatabaseError:
        integrity_ok = False
        recovery_reason = "corrupt_or_unreadable_database"

    if not integrity_ok and path.exists():
        backup_path = _backup_database(path, suffix="corrupt")
        rebuilt = True
        _replace_with_fresh_database(path)
        created = True
        integrity_ok = True
    try:
        migrated = _apply_migrations(path, ordered_migrations)
    except Exception as exc:
        restored_folders = restored_folders or _snapshot_folders_if_possible(path)
        failure_name = (
            exc.original_exception_name
            if isinstance(exc, MigrationExecutionError)
            else type(exc).__name__
        )
        recovery_reason = recovery_reason or f"migration_failed:{failure_name}"
        del exc
        gc.collect()
        time.sleep(0.05)
        backup_path = backup_path or _backup_database(path, suffix="migration-failed")
        rebuilt = True
        recreated_database = True
        try:
            _replace_with_fresh_database(path)
        except PermissionError:
            recreated_database = False
        _apply_migrations(path, ordered_migrations)
        if recreated_database and restored_folders:
            _restore_folders(path, restored_folders)
        integrity_ok = True
        return DatabaseBootstrapResult(
            database_path=path,
            schema_version=_read_schema_version(path),
            created=recreated_database,
            migrated=True,
            integrity_ok=integrity_ok,
            rebuilt=rebuilt,
            backup_path=backup_path,
            restored_folder_count=len(restored_folders),
            recovery_reason=recovery_reason,
        )

    if rebuilt and restored_folders:
        _restore_folders(path, restored_folders)

    return DatabaseBootstrapResult(
        database_path=path,
        schema_version=_read_schema_version(path),
        created=created,
        migrated=migrated,
        integrity_ok=integrity_ok,
        rebuilt=rebuilt,
        backup_path=backup_path,
        restored_folder_count=len(restored_folders) if rebuilt else 0,
        recovery_reason=recovery_reason,
    )


def _validate_migrations(migrations: Sequence[Migration]) -> tuple[Migration, ...]:
    ordered = tuple(sorted(migrations, key=lambda migration: migration.version))
    versions = [migration.version for migration in ordered]
    if not versions:
        raise ValueError("At least one migration is required.")
    if versions[0] != 1:
        raise ValueError("Migration versions must start at 1.")
    if versions != list(range(1, len(versions) + 1)):
        raise ValueError("Migration versions must be consecutive.")
    return ordered


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def _ensure_version_table(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER NOT NULL
        );
        """
    )
    row = connection.execute("SELECT COUNT(*) AS row_count FROM schema_version").fetchone()
    if row["row_count"] == 0:
        connection.execute("INSERT INTO schema_version (version) VALUES (0)")
    elif row["row_count"] > 1:
        latest_version = connection.execute(
            "SELECT MAX(version) AS version FROM schema_version"
        ).fetchone()["version"]
        connection.execute("DELETE FROM schema_version")
        connection.execute(
            "INSERT INTO schema_version (version) VALUES (?)",
            (int(latest_version or 0),),
        )


def _read_version(connection: sqlite3.Connection) -> int:
    _ensure_version_table(connection)
    row = connection.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
    return int(row["version"])


def _set_version(connection: sqlite3.Connection, version: int) -> None:
    connection.execute("UPDATE schema_version SET version = ?", (version,))


def _apply_migrations(database_path: Path, migrations: Sequence[Migration]) -> bool:
    applied_any = False
    connection = _connect(database_path)
    failure_name: str | None = None
    try:
        current_version = _read_version(connection)
        for migration in migrations:
            if migration.version <= current_version:
                continue
            try:
                migration.apply(connection)
                _set_version(connection, migration.version)
                connection.commit()
            except Exception as exc:
                connection.rollback()
                failure_name = type(exc).__name__
                break
            applied_any = True
    finally:
        connection.close()
    if failure_name is not None:
        raise MigrationExecutionError(failure_name)
    return applied_any


def _check_integrity(database_path: Path) -> bool:
    if not database_path.exists():
        return True
    with closing(_connect(database_path)) as connection:
        result = connection.execute("PRAGMA quick_check;").fetchone()
        return bool(result) and result[0] == "ok"


def _snapshot_folders(database_path: Path) -> tuple[FolderRecord, ...]:
    if not database_path.exists():
        return ()
    with closing(_connect(database_path)) as connection:
        if not _table_exists(connection, "folders"):
            return ()
        rows = connection.execute(
            """
            SELECT path, role, is_protected, priority, is_excluded, custom_group
            FROM folders
            ORDER BY id
            """
        ).fetchall()
    return tuple(
        FolderRecord(
            path=row["path"],
            role=row["role"],
            is_protected=bool(row["is_protected"]),
            priority=int(row["priority"]),
            is_excluded=bool(row["is_excluded"]),
            custom_group=row["custom_group"],
        )
        for row in rows
    )


def _snapshot_folders_if_possible(database_path: Path) -> tuple[FolderRecord, ...]:
    try:
        return _snapshot_folders(database_path)
    except sqlite3.DatabaseError:
        return ()


def _restore_folders(database_path: Path, folders: Sequence[FolderRecord]) -> None:
    if not folders:
        return
    with closing(_connect(database_path)) as connection:
        with connection:
            connection.executemany(
                """
                INSERT OR REPLACE INTO folders (
                    path,
                    role,
                    is_protected,
                    priority,
                    is_excluded,
                    custom_group
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        folder.path,
                        folder.role,
                        int(folder.is_protected),
                        folder.priority,
                        int(folder.is_excluded),
                        folder.custom_group,
                    )
                    for folder in folders
                ],
            )


def _read_schema_version(database_path: Path) -> int:
    with closing(_connect(database_path)) as connection:
        return _read_version(connection)


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
    row = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _column_exists(connection: sqlite3.Connection, table_name: str, column_name: str) -> bool:
    rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(row["name"] == column_name for row in rows)


def _add_column_if_missing(
    connection: sqlite3.Connection,
    table_name: str,
    column_name: str,
    column_type: str,
) -> None:
    if _column_exists(connection, table_name, column_name):
        return
    connection.execute(
        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
    )


def _backup_database(database_path: Path, *, suffix: str) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    backup_path = database_path.with_suffix(f"{database_path.suffix}.{suffix}.{timestamp}.bak")
    shutil.copy2(database_path, backup_path)
    return backup_path


def _replace_with_fresh_database(database_path: Path) -> None:
    if database_path.exists():
        for attempt in range(5):
            try:
                database_path.unlink()
                break
            except PermissionError:
                if attempt == 4:
                    raise
                gc.collect()
                time.sleep(0.05)
