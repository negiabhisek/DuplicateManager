import sqlite3
from pathlib import Path

from duplicatemanager.persistence import CURRENT_SCHEMA_VERSION, Migration, initialize_database


def _read_version(database_path: Path) -> int:
    with sqlite3.connect(database_path) as connection:
        return connection.execute("SELECT version FROM schema_version").fetchone()[0]


def test_initialize_database_creates_schema_and_version(tmp_path):
    database_path = tmp_path / "duplicate-manager.db"

    result = initialize_database(database_path)

    assert result.database_path == database_path
    assert result.created is True
    assert result.migrated is True
    assert result.integrity_ok is True
    assert result.rebuilt is False
    assert result.schema_version == CURRENT_SCHEMA_VERSION

    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert "schema_version" in tables
    assert "folders" in tables
    assert "scan_sessions" in tables
    assert "files" in tables
    assert "hashes" in tables
    assert "actions" in tables
    assert "skipped_files" in tables

    with sqlite3.connect(database_path) as connection:
        file_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(files)").fetchall()
        }

    assert {
        "canonical_path",
        "display_path",
        "volume_id",
        "size_bytes",
        "mtime_ns",
        "ctime_ns",
        "device_id",
        "file_id",
    }.issubset(file_columns)


def test_initialize_database_is_idempotent_and_applies_pending_migrations_once(tmp_path):
    database_path = tmp_path / "duplicate-manager.db"
    execution_log: list[str] = []

    def apply_v1(connection: sqlite3.Connection) -> None:
        execution_log.append("v1")
        connection.execute("CREATE TABLE IF NOT EXISTS example_v1 (id INTEGER PRIMARY KEY)")

    def apply_v2(connection: sqlite3.Connection) -> None:
        execution_log.append("v2")
        connection.execute("CREATE TABLE IF NOT EXISTS example_v2 (id INTEGER PRIMARY KEY)")

    migrations = (
        Migration(version=1, name="example_v1", apply=apply_v1),
        Migration(version=2, name="example_v2", apply=apply_v2),
    )

    first_result = initialize_database(database_path, migrations=migrations)
    second_result = initialize_database(database_path, migrations=migrations)

    assert first_result.schema_version == 2
    assert first_result.migrated is True
    assert second_result.schema_version == 2
    assert second_result.migrated is False
    assert execution_log == ["v1", "v2"]
    assert _read_version(database_path) == 2


def test_initialize_database_rebuilds_corrupt_database_and_keeps_backup(tmp_path):
    database_path = tmp_path / "duplicate-manager.db"
    database_path.write_bytes(b"this is not a sqlite database")

    result = initialize_database(database_path)

    assert result.integrity_ok is True
    assert result.rebuilt is True
    assert result.backup_path is not None
    assert result.backup_path.exists()
    assert result.recovery_reason == "corrupt_or_unreadable_database"
    assert result.schema_version == CURRENT_SCHEMA_VERSION

    with sqlite3.connect(database_path) as connection:
        quick_check = connection.execute("PRAGMA quick_check;").fetchone()[0]

    assert quick_check == "ok"


def test_initialize_database_recovers_from_migration_failure_and_restores_folders(tmp_path):
    database_path = tmp_path / "duplicate-manager.db"
    initialize_database(database_path)

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO folders (path, role, is_protected, priority, is_excluded, custom_group)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("F:/Photos/Keep", "source", 1, 10, 0, "favorites"),
        )
        connection.commit()

    attempts = {"count": 0}

    def apply_v1(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                role TEXT NOT NULL DEFAULT 'normal',
                is_protected INTEGER NOT NULL DEFAULT 0,
                priority INTEGER NOT NULL DEFAULT 0,
                is_excluded INTEGER NOT NULL DEFAULT 0,
                custom_group TEXT
            )
            """
        )

    def fail_once(connection: sqlite3.Connection) -> None:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise RuntimeError("boom")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS migration_recovery_marker (id INTEGER PRIMARY KEY)"
        )

    migrations = (
        Migration(version=1, name="foundational_schema", apply=apply_v1),
        Migration(version=2, name="file_identity_metadata", apply=lambda connection: None),
        Migration(version=3, name="link_and_missing_metadata", apply=lambda connection: None),
        Migration(version=4, name="action_items_schema", apply=lambda connection: None),
        Migration(version=5, name="media_metadata_and_similarity", apply=lambda connection: None),
        Migration(version=6, name="fail_once", apply=fail_once),
    )

    result = initialize_database(database_path, migrations=migrations)

    assert result.rebuilt is True
    assert result.backup_path is not None
    assert result.backup_path.exists()
    assert result.restored_folder_count == 1
    assert result.recovery_reason == "migration_failed:RuntimeError"
    assert result.schema_version == 6

    with sqlite3.connect(database_path) as connection:
        restored_rows = connection.execute(
            """
            SELECT path, role, is_protected, priority, is_excluded, custom_group
            FROM folders
            """
        ).fetchall()

    assert restored_rows == [("F:/Photos/Keep", "source", 1, 10, 0, "favorites")]


def test_initialize_database_upgrades_us003_schema_with_file_identity_columns(tmp_path):
    database_path = tmp_path / "duplicate-manager.db"

    def apply_v1(connection: sqlite3.Connection) -> None:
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

    legacy_result = initialize_database(
        database_path,
        migrations=(Migration(version=1, name="foundational_schema", apply=apply_v1),),
    )
    upgraded_result = initialize_database(database_path)

    assert legacy_result.schema_version == 1
    assert upgraded_result.schema_version == CURRENT_SCHEMA_VERSION
    assert upgraded_result.migrated is True

    with sqlite3.connect(database_path) as connection:
        file_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(files)").fetchall()
        }

    assert {
        "volume_id",
        "size_bytes",
        "mtime_ns",
        "ctime_ns",
        "device_id",
        "file_id",
    }.issubset(file_columns)
