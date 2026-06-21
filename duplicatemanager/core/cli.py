"""Command-line interface (CLI) / Developer runner for exact duplicate scans.

US-008 implementation.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sqlite3
import sys
from typing import Sequence

from rich.console import Console
from rich.table import Table

from duplicatemanager.core.filesystem import canonicalize_path
from duplicatemanager.core.scanner import scan_directory, ScanError
from duplicatemanager.core.indexer import ExactIndexer
from duplicatemanager.core.exact_duplicates import ExactGroupingEngine
from duplicatemanager.persistence import (
    initialize_database,
    create_scan_session,
    complete_scan_session,
    upsert_file_record,
    mark_unseen_files_missing,
    insert_skipped_file,
)

console = Console()


def parse_args(args: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for DuplicateManager CLI."""
    parser = argparse.ArgumentParser(
        description="DuplicateManager CLI & developer runner for exact duplicate scanning."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Positional folder paths to scan as 'normal' directories.",
    )
    parser.add_argument(
        "--db",
        type=str,
        help="Path to the SQLite database file. Defaults to duplicatemanager.db in default app data.",
    )
    parser.add_argument(
        "--source",
        "-s",
        action="append",
        default=[],
        help="Add a directory with the 'source' role (curated cleanup). Can be specified multiple times.",
    )
    parser.add_argument(
        "--destination",
        "-d",
        action="append",
        default=[],
        help="Add a directory with the 'destination' role (curated cleanup). Can be specified multiple times.",
    )
    parser.add_argument(
        "--exclude",
        "-e",
        action="append",
        default=[],
        help="Add a directory to exclude from scanning. Can be specified multiple times.",
    )
    parser.add_argument(
        "--follow-links",
        action="store_true",
        help="Follow directory symbolic links and junctions.",
    )
    parser.add_argument(
        "--hash-chunk-size",
        type=int,
        default=65536,
        help="Buffer size for hashing files (default: 64 KB).",
    )
    return parser.parse_args(args)


def run_cli(args_namespace: argparse.Namespace) -> int:
    """Execute the scanning, indexing, and duplicate grouping pipeline from CLI options."""
    # 1. Determine database path
    from duplicatemanager.config import build_settings
    settings = build_settings(database_path=args_namespace.db)
    db_path = settings.database_path

    console.print(f"[bold blue]Initializing database at:[/bold blue] {db_path}")
    bootstrap = initialize_database(db_path)
    if not bootstrap.integrity_ok:
        console.print("[bold red]Database integrity check failed. Exiting.[/bold red]")
        return 1

    # 2. Register folder configs
    # We clear the existing configured folders and add the ones specified on CLI
    # to avoid mixing older config with CLI requests.
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        
        # Clear existing configured folders
        conn.execute("DELETE FROM folders")
        
        folders_to_insert = []
        
        # Add normal paths
        for path in args_namespace.paths:
            folders_to_insert.append((canonicalize_path(path), "normal", 0, 0, 0))
            
        # Add source paths
        for path in args_namespace.source:
            folders_to_insert.append((canonicalize_path(path), "source", 0, 10, 0))
            
        # Add destination paths
        for path in args_namespace.destination:
            folders_to_insert.append((canonicalize_path(path), "destination", 0, 5, 0))
            
        # Add exclude paths
        for path in args_namespace.exclude:
            folders_to_insert.append((canonicalize_path(path), "excluded", 0, 0, 1))

        if not folders_to_insert:
            console.print("[yellow]No folders specified to scan. Specify paths or use --source/--destination options.[/yellow]")
            return 0

        with conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO folders (path, role, is_protected, priority, is_excluded)
                VALUES (?, ?, ?, ?, ?)
                """,
                folders_to_insert,
            )

        # 3. Perform recursive scanning
        # Fetch active folders to scan
        cursor = conn.execute("SELECT path FROM folders WHERE is_excluded = 0")
        active_folders = [row["path"] for row in cursor.fetchall()]
        
        cursor_excl = conn.execute("SELECT path FROM folders WHERE is_excluded = 1")
        exclude_paths = [row["path"] for row in cursor_excl.fetchall()]

        if not active_folders:
            console.print("[yellow]No active folders to scan after exclusions.[/yellow]")
            return 0

        console.print("[bold green]Starting recursive scan...[/bold green]")
        session_id = create_scan_session(conn)

        for folder_path in active_folders:
            console.print(f"Scanning folder: {folder_path}")
            for item in scan_directory(
                folder_path,
                exclude_paths=exclude_paths,
                follow_links=args_namespace.follow_links,
            ):
                if isinstance(item, ScanError):
                    insert_skipped_file(conn, item.path, item.reason, session_id)
                else:
                    upsert_file_record(conn, item, session_id)

            mark_unseen_files_missing(conn, folder_path, session_id)

        complete_scan_session(conn, session_id)
        conn.commit()

        # 4. Perform staged indexing
        console.print("[bold green]Running exact hash indexer...[/bold green]")
        indexer = ExactIndexer(conn, hash_chunk_size=args_namespace.hash_chunk_size)
        files_hashed = indexer.index()
        console.print(f"Hashed/indexed {files_hashed} files.")

        # 5. Extract duplicate groups
        console.print("[bold green]Analyzing duplicate groups...[/bold green]")
        grouping_engine = ExactGroupingEngine(conn)
        groups = grouping_engine.get_duplicate_groups()

        if not groups:
            console.print("[bold green]No exact duplicate groups found.[/bold green]")
            return 0

        # Print results using rich tables
        console.print(f"[bold green]Found {len(groups)} exact duplicate groups:[/bold green]\n")

        for i, group in enumerate(groups, 1):
            table = Table(
                title=f"Group {i} (Hash: {group.full_hash[:12]}..., Size: {group.size_bytes} bytes, Relationships: {', '.join(group.relationships)})",
                title_justify="left",
                show_header=True,
                header_style="bold magenta",
            )
            table.add_column("Physical Cluster", style="dim", width=18)
            table.add_column("Path", style="cyan")
            table.add_column("Role", style="green")
            table.add_column("Priority", style="yellow")
            table.add_column("Protected", style="red")

            for p_idx, p_group in enumerate(group.physical_files, 1):
                p_label = f"Physical File #{p_idx}"
                # If there are hard links, print each path
                for f in p_group.files:
                    table.add_row(
                        p_label,
                        f.display_path,
                        f.folder_role or "N/A",
                        str(f.priority),
                        "Yes" if f.is_protected else "No",
                    )
                    # Label physical file on the first row only
                    p_label = ""

            console.print(table)
            console.print()

    return 0


def main(args: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parsed = parse_args(args)
    return run_cli(parsed)
