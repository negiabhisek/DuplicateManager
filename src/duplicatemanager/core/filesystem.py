"""Cross-platform path normalization and physical file identity helpers.

US-004 establishes a small set of primitives for later scanner and indexer
stories. The canonical path is the normalized comparison key used for matching
and persistence, while the display path preserves the original user-facing
string separately for UI/reporting.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import ntpath
import os
import posixpath
from typing import Any


CTIME_SEMANTICS = (
    "Platform-equivalent ctime: creation time on Windows, metadata-change time on "
    "Unix-like systems. It is useful context, not a standalone identity signal."
)


@dataclass(frozen=True)
class FileIdentity:
    """Normalized path and physical file identity information.

    `device_id` + `file_id` distinguish hard links on the same volume from
    independent files with the same contents on other volumes. When filesystem
    identifiers are unavailable, callers can still fall back to canonical path.
    """

    canonical_path: str
    display_path: str
    volume_id: str | None
    size_bytes: int | None
    mtime_ns: int | None
    ctime_ns: int | None
    device_id: int | None
    file_id: int | None
    is_symlink: bool = False
    is_junction: bool = False
    is_mount: bool = False
    target_path: str | None = None
    is_missing: bool = False

    @property
    def ctime_semantics(self) -> str:
        return CTIME_SEMANTICS

    @property
    def physical_identity_key(self) -> tuple[object, ...]:
        if (
            self.device_id is not None
            and self.file_id is not None
            and not (self.device_id == 0 and self.file_id == 0)
        ):
            return ("device-file", self.device_id, self.file_id)
        if self.volume_id is not None:
            return ("path-volume", self.volume_id, self.canonical_path)
        return ("path", self.canonical_path)

    def refers_to_same_physical_file(self, other: "FileIdentity") -> bool:
        if (
            self.device_id is not None
            and self.file_id is not None
            and not (self.device_id == 0 and self.file_id == 0)
        ):
            if (
                other.device_id is not None
                and other.file_id is not None
                and not (other.device_id == 0 and other.file_id == 0)
            ):
                return self.device_id == other.device_id and self.file_id == other.file_id
        return self.canonical_path == other.canonical_path


def default_case_sensitive(*, platform: str | None = None) -> bool:
    """Return the default comparison behavior for the requested platform.

    macOS can be case-sensitive or case-insensitive depending on the volume, so
    callers can override `case_sensitive` explicitly when they know better than
    the host-level default.
    """

    return _platform_key(platform) != "windows"


def display_path(path: str | os.PathLike[str]) -> str:
    """Return the original user-facing path string without canonicalization."""

    return os.fspath(path)


def canonicalize_path(
    path: str | os.PathLike[str],
    *,
    case_sensitive: bool | None = None,
    platform: str | None = None,
    base_dir: str | os.PathLike[str] | None = None,
) -> str:
    """Return a canonical comparison key for a path.

    For native-platform paths we use `Path.resolve(strict=False)` to collapse
    `.`/`..` safely without requiring the target to exist. For explicit foreign
    platform normalization in tests or synthetic fixtures, we fall back to the
    corresponding stdlib path module.
    """

    raw_path = display_path(path)
    platform_key = _platform_key(platform)
    case_sensitive = (
        default_case_sensitive(platform=platform_key)
        if case_sensitive is None
        else case_sensitive
    )

    if platform is None:
        return _canonicalize_native_path(
            raw_path,
            case_sensitive=case_sensitive,
            base_dir=base_dir,
        )

    return _canonicalize_foreign_path(
        raw_path,
        platform_key=platform_key,
        case_sensitive=case_sensitive,
        base_dir=base_dir,
    )


def volume_identifier(
    canonical_path: str,
    *,
    platform: str | None = None,
) -> str | None:
    """Return the normalized volume/root identifier for a canonical path."""

    platform_key = _platform_key(platform)
    if platform_key == "windows":
        drive, _ = ntpath.splitdrive(canonical_path)
        if drive:
            return drive
        return None

    return "/" if canonical_path.startswith("/") else None


def build_file_identity(
    path: str | os.PathLike[str],
    *,
    stat_result: Any | None = None,
    case_sensitive: bool | None = None,
    platform: str | None = None,
    base_dir: str | os.PathLike[str] | None = None,
    is_symlink: bool = False,
    is_junction: bool = False,
    is_mount: bool = False,
    target_path: str | None = None,
    is_missing: bool = False,
) -> FileIdentity:
    """Build a normalized file identity record from a path and stat data."""

    canonical_path = canonicalize_path(
        path,
        case_sensitive=case_sensitive,
        platform=platform,
        base_dir=base_dir,
    )
    resolved_platform = _platform_key(platform)
    stats = stat_result if stat_result is not None else Path(path).stat()

    return FileIdentity(
        canonical_path=canonical_path,
        display_path=display_path(path),
        volume_id=volume_identifier(canonical_path, platform=resolved_platform),
        size_bytes=_coerce_optional_int(getattr(stats, "st_size", None)),
        mtime_ns=_extract_timestamp_ns(stats, "st_mtime_ns", "st_mtime"),
        ctime_ns=_extract_timestamp_ns(stats, "st_ctime_ns", "st_ctime"),
        device_id=_coerce_optional_int(getattr(stats, "st_dev", None)),
        file_id=_coerce_optional_int(getattr(stats, "st_ino", None)),
        is_symlink=is_symlink,
        is_junction=is_junction,
        is_mount=is_mount,
        target_path=target_path,
        is_missing=is_missing,
    )


def _canonicalize_native_path(
    raw_path: str,
    *,
    case_sensitive: bool,
    base_dir: str | os.PathLike[str] | None,
) -> str:
    candidate = Path(raw_path).expanduser()
    if base_dir is not None and not candidate.is_absolute():
        candidate = Path(base_dir) / candidate

    canonical = str(candidate.resolve(strict=False))
    return _apply_case_normalization(
        canonical,
        case_sensitive=case_sensitive,
        platform_key=_platform_key(None),
    )


def _canonicalize_foreign_path(
    raw_path: str,
    *,
    platform_key: str,
    case_sensitive: bool,
    base_dir: str | os.PathLike[str] | None,
) -> str:
    path_module = ntpath if platform_key == "windows" else posixpath
    base = os.fspath(base_dir) if base_dir is not None else path_module.abspath(path_module.curdir)
    expanded = path_module.expanduser(raw_path)
    absolute = (
        expanded
        if path_module.isabs(expanded)
        else path_module.join(base, expanded)
    )
    canonical = path_module.normpath(absolute)
    return _apply_case_normalization(
        canonical,
        case_sensitive=case_sensitive,
        platform_key=platform_key,
    )


def _platform_key(platform: str | None) -> str:
    if platform is None:
        return "windows" if os.name == "nt" else "posix"

    normalized = platform.strip().lower()
    if normalized in {"nt", "windows", "win32"}:
        return "windows"
    if normalized in {"posix", "linux", "darwin", "mac", "macos"}:
        return "posix"
    raise ValueError(f"Unsupported platform value: {platform}")


def _coerce_optional_int(value: Any | None) -> int | None:
    if value is None:
        return None
    val = int(value)
    # Ensure it fits into SQLite signed 64-bit INTEGER (convert from unsigned if necessary)
    val = val & 0xffffffffffffffff
    if val >= 0x8000000000000000:
        val -= 0x10000000000000000
    return val


def _extract_timestamp_ns(
    stat_result: Any,
    nanosecond_attr: str,
    second_attr: str,
) -> int | None:
    nanosecond_value = getattr(stat_result, nanosecond_attr, None)
    if nanosecond_value is not None:
        return int(nanosecond_value)

    second_value = getattr(stat_result, second_attr, None)
    if second_value is None:
        return None
    return int(float(second_value) * 1_000_000_000)


def _apply_case_normalization(
    canonical_path: str,
    *,
    case_sensitive: bool,
    platform_key: str,
) -> str:
    if case_sensitive:
        return canonical_path
    if platform_key == "windows":
        return ntpath.normcase(canonical_path)
    return canonical_path.lower()
