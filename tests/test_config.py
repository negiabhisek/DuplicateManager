from pathlib import Path

from duplicatemanager.config import (
    DEFAULT_DATABASE_FILENAME,
    ExtensionSettings,
    build_settings,
    default_app_data_dir,
)


def test_default_app_data_dir_is_not_archive_specific():
    app_data_dir = default_app_data_dir()

    assert isinstance(app_data_dir, Path)
    assert "F:\\Photos" not in str(app_data_dir)


def test_database_path_defaults_under_app_data_dir(tmp_path):
    settings = build_settings(app_data_dir=tmp_path)

    assert settings.app_data_dir == tmp_path
    assert settings.database_path == tmp_path / DEFAULT_DATABASE_FILENAME


def test_database_path_can_be_overridden(tmp_path):
    db_path = tmp_path / "custom.sqlite3"

    settings = build_settings(app_data_dir=tmp_path / "appdata", database_path=db_path)

    assert settings.app_data_dir == tmp_path / "appdata"
    assert settings.database_path == db_path


def test_backup_root_worker_count_and_extensions_can_be_overridden(tmp_path):
    extensions = ExtensionSettings(
        include_extensions=(".jpg", ".mp4"),
        exclude_extensions=(".tmp",),
    )

    settings = build_settings(
        app_data_dir=tmp_path / "appdata",
        backup_root=tmp_path / "backup",
        worker_count=2,
        extensions=extensions,
    )

    assert settings.backup_root == tmp_path / "backup"
    assert settings.worker_count == 2
    assert settings.extensions == extensions


def test_settings_load_save(tmp_path):
    from duplicatemanager.config import load_settings, save_settings, build_settings, ExtensionSettings
    
    # Create config setting
    ext = ExtensionSettings(
        include_extensions=(".jpg", ".png"),
        exclude_extensions=(".tmp",),
    )
    settings = build_settings(
        app_data_dir=tmp_path,
        database_path=tmp_path / "custom.db",
        backup_root=tmp_path / "backup",
        worker_count=5,
        throttle_delay=1.5,
        default_action_mode="backup",
        extensions=ext,
    )
    
    # Save settings
    save_settings(settings)
    
    # Load settings
    loaded = load_settings(tmp_path)
    
    # Assert values
    assert loaded.database_path == settings.database_path
    assert loaded.backup_root == settings.backup_root
    assert loaded.worker_count == 5
    assert loaded.throttle_delay == 1.5
    assert loaded.default_action_mode == "backup"
    assert loaded.extensions.include_extensions == (".jpg", ".png")
    assert loaded.extensions.exclude_extensions == (".tmp",)

