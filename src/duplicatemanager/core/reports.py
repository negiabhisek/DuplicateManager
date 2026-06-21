"""CSV and JSON report exporters for DuplicateManager.

US-012 implementation.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from typing import Sequence

from duplicatemanager.core.exact_duplicates import ExactDuplicateGroup
from duplicatemanager.core.keeper import KeeperEngine


def get_latest_action_statuses(connection: sqlite3.Connection) -> dict[str, tuple[str, str | None]]:
    """Retrieve the latest action status and error message for each canonical file path."""
    cursor = connection.execute(
        """
        SELECT ai.original_path, ai.status, ai.error_message
        FROM action_items ai
        JOIN (
            SELECT original_path, MAX(id) as max_id
            FROM action_items
            GROUP BY original_path
        ) latest ON ai.id = latest.max_id
        """
    )
    return {row["original_path"]: (row["status"], row["error_message"]) for row in cursor.fetchall()}


def generate_report_data(
    groups: Sequence[ExactDuplicateGroup],
    keeper_engine: KeeperEngine,
    connection: sqlite3.Connection | None = None,
) -> list[dict]:
    """Generate a structured list of dictionaries representing the duplicate reports."""
    statuses = {}
    if connection is not None:
        statuses = get_latest_action_statuses(connection)

    report_rows = []
    for group in groups:
        keeper = keeper_engine.select_keeper(group.all_files)
        keeper_path = keeper.canonical_path if keeper else ""

        for f in group.all_files:
            is_keeper = (f.canonical_path == keeper_path)
            action_status, error_status = statuses.get(f.canonical_path, ("none", ""))

            row = {
                "group_id": group.full_hash,
                "keeper_path": keeper_path,
                "file_path": f.canonical_path,
                "is_keeper": is_keeper,
                "hash": group.full_hash,
                "similarity_score": "N/A",  # Exact duplicate is always N/A
                "action_status": action_status,
                "error_status": error_status or "",
            }
            report_rows.append(row)

    return report_rows


def export_report_csv(
    file_path: str,
    groups: Sequence[ExactDuplicateGroup],
    keeper_engine: KeeperEngine,
    connection: sqlite3.Connection | None = None,
) -> None:
    """Export duplicate groups details to a CSV file."""
    data = generate_report_data(groups, keeper_engine, connection)
    
    headers = [
        "group_id",
        "keeper_path",
        "file_path",
        "is_keeper",
        "hash",
        "similarity_score",
        "action_status",
        "error_status",
    ]

    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(data)


def export_report_json(
    file_path: str,
    groups: Sequence[ExactDuplicateGroup],
    keeper_engine: KeeperEngine,
    connection: sqlite3.Connection | None = None,
) -> None:
    """Export duplicate groups details to a JSON file."""
    data = generate_report_data(groups, keeper_engine, connection)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
