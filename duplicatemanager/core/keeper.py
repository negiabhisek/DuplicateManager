"""Keeper selection engine using configurable rules for DuplicateManager.

US-009 implementation.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Sequence
from duplicatemanager.core.exact_duplicates import ExactDuplicateFile, ExactDuplicateGroup

COPY_PATTERN = re.compile(r'[-_\s]+(copy|\(\d+\)|\d+)\.?$', re.IGNORECASE)


def is_backup_or_temp(path_str: str) -> bool:
    """Check if the path contains typical backup or temporary indicators in its parts."""
    parts = [part.lower() for part in Path(path_str).parts]
    return any(x in parts for x in ["backup", "temp", "tmp"])


def is_copy_looking(path_str: str) -> bool:
    """Check if the filename stem looks like a copy of an original file."""
    stem = Path(path_str).stem
    return bool(COPY_PATTERN.search(stem))


class KeeperEngine:
    """Selects the best keeper file from a duplicate group based on configurable rules."""

    DEFAULT_RULES = ["protected", "priority", "path_type", "original_name", "age"]

    def __init__(self, rule_order: Sequence[str] | None = None) -> None:
        self.rule_order = list(rule_order) if rule_order is not None else self.DEFAULT_RULES

    def _get_rule_value(self, f: ExactDuplicateFile, rule: str) -> object:
        """Calculate the sorting value for a rule. Lower value means more preferred."""
        if rule == "protected":
            return 0 if f.is_protected else 1
        elif rule == "priority":
            return -f.priority  # Higher priority should sort first (more negative)
        elif rule == "path_type":
            return 1 if is_backup_or_temp(f.canonical_path) else 0
        elif rule == "original_name":
            return 1 if is_copy_looking(f.canonical_path) else 0
        elif rule == "age":
            # Prefer oldest file (lower timestamp)
            timestamp = f.mtime_ns if f.mtime_ns is not None else f.ctime_ns
            return timestamp if timestamp is not None else float("inf")
        else:
            raise ValueError(f"Unknown keeper rule: {rule}")

    def get_sorting_key(self, f: ExactDuplicateFile) -> tuple:
        """Generate a composite sorting key for a file. Lower values sort first (preferred)."""
        key_parts = []
        for rule in self.rule_order:
            key_parts.append(self._get_rule_value(f, rule))
        
        # Tie breakers
        key_parts.append(len(f.canonical_path))
        key_parts.append(f.canonical_path)
        return tuple(key_parts)

    def select_keeper(self, files: list[ExactDuplicateFile]) -> ExactDuplicateFile | None:
        """Select and return the best keeper file from the list.

        Returns None if the list is empty.
        """
        if not files:
            return None
        # Sort files ascending based on sorting key. The first one is the best keeper.
        sorted_files = sorted(files, key=self.get_sorting_key)
        return sorted_files[0]

    def process_group(self, group: ExactDuplicateGroup) -> tuple[ExactDuplicateFile | None, list[ExactDuplicateFile]]:
        """Identify the keeper and duplicate candidate files in a group.

        Returns:
            A tuple of (keeper, duplicates_to_action).
            If all files in the group are protected, returns (keeper, []) to prevent any auto-deletion.
        """
        all_files = group.all_files
        keeper = self.select_keeper(all_files)
        if keeper is None:
            return None, []

        # If all files are protected, no file can be auto-deleted.
        all_protected = all(f.is_protected for f in all_files)
        if all_protected:
            return keeper, []

        # Otherwise, the duplicates are all files that are not the keeper and are not protected.
        duplicates = []
        for f in all_files:
            if f.canonical_path != keeper.canonical_path:
                if not f.is_protected:
                    duplicates.append(f)
        return keeper, duplicates
