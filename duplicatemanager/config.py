"""Configuration and app path helpers.

This module is intentionally small for US-002. It establishes cross-platform
defaults and deterministic overrides without introducing persistence, SQLite
schema management, scanning, or GUI settings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from platformdirs import PlatformDirs


APP_NAME = "DuplicateManager"
APP_AUTHOR = "DuplicateManager"
DEFAULT_DATABASE_FILENAME = "duplicatemanager.db"
DEFAULT_WORKER_COUNT = 4


@dataclass(frozen=True)
class ExtensionSettings:
    """Placeholder extension settings for later scanner/media stories."""

    include_extensions: tuple[str, ...] = field(default_factory=tuple)
    exclude_extensions: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class AppSettings:
    """Runtime settings that are safe to construct without side effects."""

    app_data_dir: Path
    database_path: Path
    backup_root: Path | None = None
    worker_count: int = DEFAULT_WORKER_COUNT
    throttle_delay: float = 0.0
    default_action_mode: str = "trash"
    keeper_rules: tuple[str, ...] = ("protected", "priority", "path_type", "original_name", "age")
    extensions: ExtensionSettings = field(default_factory=ExtensionSettings)


def default_app_data_dir(
    *,
    app_name: str = APP_NAME,
    app_author: str = APP_AUTHOR,
) -> Path:
    """Return the platform-appropriate writable app data directory."""
    return Path(PlatformDirs(appname=app_name, appauthor=app_author).user_data_dir)


def build_settings(
    *,
    app_data_dir: str | Path | None = None,
    database_path: str | Path | None = None,
    backup_root: str | Path | None = None,
    worker_count: int = DEFAULT_WORKER_COUNT,
    throttle_delay: float = 0.0,
    default_action_mode: str = "trash",
    keeper_rules: tuple[str, ...] = ("protected", "priority", "path_type", "original_name", "age"),
    extensions: ExtensionSettings | None = None,
) -> AppSettings:
    """Build settings with deterministic overrides for tests and future UI."""
    resolved_app_data_dir = Path(app_data_dir) if app_data_dir is not None else default_app_data_dir()
    resolved_database_path = (
        Path(database_path)
        if database_path is not None
        else resolved_app_data_dir / DEFAULT_DATABASE_FILENAME
    )
    resolved_backup_root = Path(backup_root) if backup_root is not None else None

    return AppSettings(
        app_data_dir=resolved_app_data_dir,
        database_path=resolved_database_path,
        backup_root=resolved_backup_root,
        worker_count=worker_count,
        throttle_delay=throttle_delay,
        default_action_mode=default_action_mode,
        keeper_rules=keeper_rules,
        extensions=extensions or ExtensionSettings(),
    )


def load_settings(app_data_dir: Path | None = None) -> AppSettings:
    """Load settings from settings.json or return defaults."""
    resolved_app_data_dir = Path(app_data_dir) if app_data_dir is not None else default_app_data_dir()
    config_file = resolved_app_data_dir / "settings.json"
    if config_file.exists():
        try:
            import json
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            ext_data = data.get("extensions", {})
            extensions = ExtensionSettings(
                include_extensions=tuple(ext_data.get("include_extensions", [])),
                exclude_extensions=tuple(ext_data.get("exclude_extensions", [])),
            )
            
            database_path_str = data.get("database_path")
            database_path = Path(database_path_str) if database_path_str else resolved_app_data_dir / DEFAULT_DATABASE_FILENAME
            
            backup_root_str = data.get("backup_root")
            backup_root = Path(backup_root_str) if backup_root_str else None
            
            return AppSettings(
                app_data_dir=resolved_app_data_dir,
                database_path=database_path,
                backup_root=backup_root,
                worker_count=int(data.get("worker_count", DEFAULT_WORKER_COUNT)),
                throttle_delay=float(data.get("throttle_delay", 0.0)),
                default_action_mode=str(data.get("default_action_mode", "trash")),
                keeper_rules=tuple(data.get("keeper_rules", ["protected", "priority", "path_type", "original_name", "age"])),
                extensions=extensions,
            )
        except Exception:
            pass
    return build_settings(app_data_dir=resolved_app_data_dir)


def save_settings(settings: AppSettings) -> None:
    """Save settings to settings.json."""
    try:
        import json
        settings.app_data_dir.mkdir(parents=True, exist_ok=True)
        config_file = settings.app_data_dir / "settings.json"
        data = {
            "database_path": str(settings.database_path),
            "backup_root": str(settings.backup_root) if settings.backup_root else None,
            "worker_count": settings.worker_count,
            "throttle_delay": settings.throttle_delay,
            "default_action_mode": settings.default_action_mode,
            "keeper_rules": list(settings.keeper_rules),
            "extensions": {
                "include_extensions": list(settings.extensions.include_extensions),
                "exclude_extensions": list(settings.extensions.exclude_extensions),
            }
        }
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass
