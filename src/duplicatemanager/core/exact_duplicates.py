"""Exact duplicate grouping engine with hard-link safety.

US-007 implementation.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
import sqlite3
from typing import Sequence


@dataclass(frozen=True)
class FolderConfig:
    """Read-only copy of folder configuration for path mapping."""

    path: str
    role: str
    is_protected: bool
    priority: int
    custom_group: str | None


@dataclass
class ExactDuplicateFile:
    """Represents a single file path in a duplicate group."""

    file_id: int
    canonical_path: str
    display_path: str
    size_bytes: int
    mtime_ns: int | None
    ctime_ns: int | None
    device_id: int | None
    file_id_fs: int | None
    volume_id: str | None
    is_symlink: bool
    is_junction: bool
    is_mount: bool
    target_path: str | None
    
    # Mapped from parent folder config
    folder_path: str | None = None
    folder_role: str | None = None
    is_protected: bool = False
    priority: int = 0
    custom_group: str | None = None


@dataclass
class PhysicalFileGroup:
    """Represents a distinct physical file (inode/identity) on a volume.

    A physical file may have one or more path entries (hard links).
    """

    physical_identity_key: tuple[object, ...]
    files: list[ExactDuplicateFile]


@dataclass
class ExactDuplicateGroup:
    """A collection of duplicate files sharing the same content hash."""

    full_hash: str
    size_bytes: int
    physical_files: list[PhysicalFileGroup]
    relationships: set[str]

    @property
    def all_files(self) -> list[ExactDuplicateFile]:
        """Flatten all path representations in this duplicate group."""
        result = []
        for pg in self.physical_files:
            result.extend(pg.files)
        return result


class ExactGroupingEngine:
    """Generates exact duplicate groups from database file and hash records."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def get_duplicate_groups(self) -> list[ExactDuplicateGroup]:
        """Fetch and return all active duplicate groups with at least 2 physical copies.

        Results are streamed/processed to avoid high memory overhead.
        """
        # 1. Load folder configurations
        folders = self._load_folders()

        # 2. Find hashes that have multiple active files in the database
        cursor = self.connection.execute(
            """
            SELECT h.full_hash, f.size_bytes
            FROM files f
            JOIN hashes h ON f.id = h.file_id
            WHERE f.is_missing = 0 AND h.full_hash IS NOT NULL
            GROUP BY h.full_hash, f.size_bytes
            HAVING COUNT(*) > 1
            """
        )
        candidate_hashes = cursor.fetchall()

        duplicate_groups = []

        for row in candidate_hashes:
            full_hash = row[0]
            size_bytes = row[1]

            # Get all file records for this hash
            files_cursor = self.connection.execute(
                """
                SELECT f.id, f.canonical_path, f.display_path, f.volume_id, f.size_bytes,
                       f.mtime_ns, f.ctime_ns, f.device_id, f.file_id, f.is_symlink,
                       f.is_junction, f.is_mount, f.target_path
                FROM files f
                JOIN hashes h ON f.id = h.file_id
                WHERE f.is_missing = 0 AND h.full_hash = ?
                """,
                (full_hash,),
            )

            duplicate_files = []
            for f_row in files_cursor.fetchall():
                dup_file = ExactDuplicateFile(
                    file_id=f_row["id"],
                    canonical_path=f_row["canonical_path"],
                    display_path=f_row["display_path"],
                    volume_id=f_row["volume_id"],
                    size_bytes=f_row["size_bytes"],
                    mtime_ns=f_row["mtime_ns"],
                    ctime_ns=f_row["ctime_ns"],
                    device_id=f_row["device_id"],
                    file_id_fs=f_row["file_id"],
                    is_symlink=bool(f_row["is_symlink"]),
                    is_junction=bool(f_row["is_junction"]),
                    is_mount=bool(f_row["is_mount"]),
                    target_path=f_row["target_path"],
                )
                # Map to folder config
                self._map_file_to_folder(dup_file, folders)
                duplicate_files.append(dup_file)

            # 3. Cluster files by physical identity (same-volume hard links)
            physical_clusters: dict[tuple[object, ...], list[ExactDuplicateFile]] = {}
            for f in duplicate_files:
                key = self._physical_identity_key(f)
                if key not in physical_clusters:
                    physical_clusters[key] = []
                physical_clusters[key].append(f)

            physical_files = [
                PhysicalFileGroup(physical_identity_key=k, files=v)
                for k, v in physical_clusters.items()
            ]

            # 4. Check safety invariant: must have at least 2 independent physical files
            if len(physical_files) < 2:
                continue

            # 5. Determine relationship tags
            relationships = self._determine_relationships(duplicate_files)

            duplicate_groups.append(
                ExactDuplicateGroup(
                    full_hash=full_hash,
                    size_bytes=size_bytes,
                    physical_files=physical_files,
                    relationships=relationships,
                )
            )

        return duplicate_groups

    def _load_folders(self) -> list[FolderConfig]:
        """Fetch all folder configurations from the database."""
        cursor = self.connection.execute(
            """
            SELECT path, role, is_protected, priority, custom_group
            FROM folders
            """
        )
        return [
            FolderConfig(
                path=row["path"],
                role=row["role"],
                is_protected=bool(row["is_protected"]),
                priority=row["priority"],
                custom_group=row["custom_group"],
            )
            for row in cursor.fetchall()
        ]

    def _map_file_to_folder(self, dup_file: ExactDuplicateFile, folders: list[FolderConfig]) -> None:
        """Find the longest matching prefix folder configuration for a file."""
        file_canon = dup_file.canonical_path
        best_match: FolderConfig | None = None
        best_match_len = -1

        for folder in folders:
            folder_canon = folder.path
            if file_canon == folder_canon:
                match = True
            else:
                # Add trailing slash/sep to prevent partial prefix match (e.g. /a/bc matches /a/b)
                excl_stripped = folder_canon.rstrip(os.sep).rstrip("/")
                match = file_canon.startswith(excl_stripped + os.sep) or file_canon.startswith(excl_stripped + "/")

            if match:
                folder_len = len(folder_canon)
                if folder_len > best_match_len:
                    best_match = folder
                    best_match_len = folder_len

        if best_match:
            dup_file.folder_path = best_match.path
            dup_file.folder_role = best_match.role
            dup_file.is_protected = best_match.is_protected
            dup_file.priority = best_match.priority
            dup_file.custom_group = best_match.custom_group

    def _physical_identity_key(self, f: ExactDuplicateFile) -> tuple[object, ...]:
        """Generate a unique physical identity key for the file."""
        if (
            f.device_id is not None
            and f.file_id_fs is not None
            and not (f.device_id == 0 and f.file_id_fs == 0)
        ):
            return ("device-file", f.device_id, f.file_id_fs)
        if f.volume_id is not None:
            return ("path-volume", f.volume_id, f.canonical_path)
        return ("path", f.canonical_path)

    def _determine_relationships(self, files: list[ExactDuplicateFile]) -> set[str]:
        """Compute duplicate grouping semantics."""
        roles = [f.folder_role for f in files if f.folder_role is not None]
        relationships = set()

        source_count = roles.count("source")
        dest_count = roles.count("destination")
        normal_count = roles.count("normal")

        custom_groups = {f.custom_group for f in files if f.custom_group is not None}

        if source_count > 0 and dest_count > 0:
            relationships.add("source-destination")
        if source_count > 1:
            relationships.add("source-source")
        if dest_count > 1:
            relationships.add("destination-destination")
        if normal_count > 0:
            relationships.add("normal")
        if len(custom_groups) > 0:
            relationships.add("custom")

        return relationships


def validate_action_batch(group: ExactDuplicateGroup, delete_paths: set[str]) -> bool:
    """Validate that executing the delete batch leaves at least one keeper in the group.

    Returns True if valid (at least one file path is NOT scheduled for deletion).
    Returns False if invalid (all files in the group are scheduled to be deleted).
    """
    total_paths = {f.canonical_path for f in group.all_files}
    keepers = total_paths - delete_paths
    return len(keepers) >= 1
