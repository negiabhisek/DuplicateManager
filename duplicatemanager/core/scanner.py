"""Recursive scanner with exclusions, links, and non-regular file handling.

US-005 recursive scanner logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import stat
from typing import Generator, Sequence

from duplicatemanager.core.filesystem import FileIdentity, build_file_identity, canonicalize_path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ScanError:
    """Represents a skipped entry or traversal error during scanning."""

    path: str
    reason: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def classify_scan_exception(exc: Exception) -> str:
    """Map filesystem exceptions to stable, classified reason strings."""
    if isinstance(exc, PermissionError):
        return "permission_denied"
    if isinstance(exc, FileNotFoundError):
        return "file_not_found"
    if isinstance(exc, OSError):
        err_str = str(exc).lower()
        if "too long" in err_str or "filename too long" in err_str:
            return "path_too_long"
        if any(w in err_str for w in ("network", "connection", "disconnected", "unreachable")):
            return "network_disconnected"
        return f"os_error_{exc.errno}" if exc.errno else "os_error"
    return type(exc).__name__


def is_excluded(path_canon: str, exclude_canonicals: set[str]) -> bool:
    """Check if a canonical path falls within any of the excluded canonical folders."""
    for excl in exclude_canonicals:
        if path_canon == excl:
            return True
        # Strip separators to ensure directory boundary check
        excl_stripped = excl.rstrip(os.sep).rstrip("/")
        if path_canon.startswith(excl_stripped + os.sep) or path_canon.startswith(excl_stripped + "/"):
            return True
    return False


def scan_directory(
    root_path: str | Path,
    *,
    exclude_paths: Sequence[str | Path] | None = None,
    follow_links: bool = False,
    include_extensions: Sequence[str] | None = None,
    exclude_extensions: Sequence[str] | None = None,
    backup_root: str | Path | None = None,
) -> Generator[FileIdentity | ScanError, None, None]:
    """Recursively scan a directory tree and yield FileIdentity or ScanError items.

    This function is a synchronous generator. It avoids recursion limits by using a stack,
    respects exclusions, classifies link types, prevents infinite loops via physical dir tracking,
    treats archives as opaque, and handles errors gracefully without crashing.
    """
    try:
        root_canon = canonicalize_path(root_path)
    except Exception as e:
        yield ScanError(os.fspath(root_path), classify_scan_exception(e))
        return

    exclude_canonicals = set()
    if exclude_paths:
        for p in exclude_paths:
            try:
                exclude_canonicals.add(canonicalize_path(p))
            except Exception as e:
                logger.warning("Failed to canonicalize exclusion path %s: %s", p, e)

    if backup_root:
        try:
            exclude_canonicals.add(canonicalize_path(backup_root))
        except Exception as e:
            logger.warning("Failed to canonicalize backup_root path %s: %s", backup_root, e)

    # Normalize extensions for case-insensitive checks
    incl_ext = {ext.strip().lower() for ext in include_extensions} if include_extensions else None
    excl_ext = {ext.strip().lower() for ext in exclude_extensions} if exclude_extensions else None

    if is_excluded(root_canon, exclude_canonicals):
        logger.info("Root path %s is excluded from scan.", root_path)
        return

    # Stack holds absolute path strings to process
    stack = [os.fspath(root_path)]
    visited_dirs: set[tuple[int, int] | str] = set()

    while stack:
        current_dir = stack.pop()
        current_canon = canonicalize_path(current_dir)

        if is_excluded(current_canon, exclude_canonicals):
            continue

        try:
            is_dir_mount = os.path.ismount(current_dir)
        except Exception:
            is_dir_mount = False

        # Classify the directory entry itself (is it a symlink or junction?)
        is_dir_sym = os.path.islink(current_dir)
        is_dir_junc = os.path.isjunction(current_dir)

        # Handle directory links
        if is_dir_sym or is_dir_junc:
            if not follow_links:
                # Yield directory link as an opaque entry instead of traversing it
                try:
                    dir_lstat = os.lstat(current_dir)
                    target = os.readlink(current_dir)
                except OSError as e:
                    yield ScanError(current_dir, classify_scan_exception(e))
                    continue

                yield build_file_identity(
                    current_dir,
                    stat_result=dir_lstat,
                    is_symlink=is_dir_sym,
                    is_junction=is_dir_junc,
                    is_mount=is_dir_mount,
                    target_path=target,
                )
                continue
            # If follow_links is True, continue to physical check

        # Obtain physical identity key for the directory to prevent loops/re-scanning
        try:
            dir_stat = os.stat(current_dir)
            dir_key: tuple[int, int] | str = (dir_stat.st_dev, dir_stat.st_ino)
            # Some platforms or virtual filesystems might return 0 for dev/ino
            if dir_stat.st_dev == 0 and dir_stat.st_ino == 0:
                dir_key = current_canon
        except OSError as e:
            yield ScanError(current_dir, classify_scan_exception(e))
            continue

        if dir_key in visited_dirs:
            continue
        visited_dirs.add(dir_key)

        # Retrieve directory entries
        try:
            entries = list(os.scandir(current_dir))
        except OSError as e:
            yield ScanError(current_dir, classify_scan_exception(e))
            continue

        for entry in entries:
            entry_path = entry.path

            try:
                entry_lstat = entry.stat(follow_symlinks=False)
            except OSError as e:
                yield ScanError(entry_path, classify_scan_exception(e))
                continue

            # Classify link status of the entry
            is_sym = os.path.islink(entry_path)
            is_junc = os.path.isjunction(entry_path)
            is_mnt = os.path.ismount(entry_path)

            # Check if this entry points to a directory (resolving symlinks if necessary)
            is_directory = entry.is_dir(follow_symlinks=False)

            if is_sym or is_junc:
                try:
                    is_target_dir = os.path.isdir(entry_path)
                except OSError:
                    is_target_dir = False

                if is_target_dir:
                    if not follow_links:
                        # Yield directory link as an opaque entry
                        try:
                            target = os.readlink(entry_path)
                        except OSError:
                            target = None
                        yield build_file_identity(
                            entry_path,
                            stat_result=entry_lstat,
                            is_symlink=is_sym,
                            is_junction=is_junc,
                            is_mount=is_mnt,
                            target_path=target,
                        )
                    else:
                        stack.append(entry_path)
                    continue
                else:
                    # File link
                    try:
                        target = os.readlink(entry_path)
                    except OSError:
                        target = None
                    yield build_file_identity(
                        entry_path,
                        stat_result=entry_lstat,
                        is_symlink=is_sym,
                        is_junction=is_junc,
                        is_mount=is_mnt,
                        target_path=target,
                    )
                    continue

            # Traversal for directories
            if is_directory:
                stack.append(entry_path)
                continue

            # Regular files
            is_reg = stat.S_ISREG(entry_lstat.st_mode)
            if is_reg:
                # Extension checking
                _, ext = os.path.splitext(entry_path)
                ext_lower = ext.lower()

                if incl_ext and ext_lower not in incl_ext:
                    continue
                if excl_ext and ext_lower in excl_ext:
                    continue

                yield build_file_identity(
                    entry_path,
                    stat_result=entry_lstat,
                    is_symlink=False,
                    is_junction=False,
                    is_mount=is_mnt,
                    target_path=None,
                )
            else:
                # Skips device nodes, pipes, sockets, etc.
                yield ScanError(entry_path, "skipped_non_regular_file")
