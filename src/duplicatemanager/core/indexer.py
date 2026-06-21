"""Resumable exact duplicate content indexer.

US-006 staged exact indexer using size, partial hash, and full hash.
"""

from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path
import sqlite3
from typing import Callable

from duplicatemanager.core.filesystem import _coerce_optional_int

logger = logging.getLogger(__name__)

DEFAULT_HASH_CHUNK_SIZE = 65536  # 64 KB


from concurrent.futures import ThreadPoolExecutor
import time


class ExactIndexer:
    """Computes and persists partial and full hashes for files with size collisions."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        hash_chunk_size: int = DEFAULT_HASH_CHUNK_SIZE,
        batch_size: int = 100,
        worker_count: int = 1,
        throttle_delay: float = 0.0,
    ) -> None:
        self.connection = connection
        self.hash_chunk_size = hash_chunk_size
        self.batch_size = batch_size
        self.worker_count = max(1, worker_count)
        self.throttle_delay = max(0.0, throttle_delay)

    def index(self, progress_callback: Callable[[int, int], bool | None] | None = None) -> int:
        """Run the staged indexing pipeline.

        Returns the number of files hashed.
        """
        # Step 1: Compute partial hashes for files with size collisions
        total_partial = self._get_count_needing_partial_hash()
        total_full = self._get_count_needing_full_hash()
        total_total = total_partial + total_full
        
        processed_count = 0

        logger.info("Found %d files needing partial hash.", total_partial)
        
        # Thread pool wrapper for partial hashing
        def process_partial(item):
            file_id, path_str, size_bytes = item
            if self.throttle_delay > 0:
                time.sleep(self.throttle_delay)
            try:
                partial_hash, full_hash, dev, ino = self._compute_partial_hash(path_str, size_bytes)
                return (file_id, partial_hash, full_hash, dev, ino, None)
            except Exception as e:
                return (file_id, None, None, None, None, e)

        # Thread pool wrapper for full hashing
        def process_full(item):
            file_id, path_str = item
            if self.throttle_delay > 0:
                time.sleep(self.throttle_delay)
            try:
                full_hash, dev, ino = self._compute_full_hash(path_str)
                return (file_id, full_hash, dev, ino, None)
            except Exception as e:
                return (file_id, None, None, None, e)

        # Execute partial hashing with thread pool
        with ThreadPoolExecutor(max_workers=self.worker_count) as executor:
            while True:
                batch_items = self._get_files_needing_partial_hash_batch(self.batch_size)
                if not batch_items:
                    break
                
                results = list(executor.map(process_partial, batch_items))
                
                save_batch = []
                for file_id, partial_hash, full_hash, dev, ino, err in results:
                    if err is not None:
                        logger.warning("Failed to compute partial hash: %s", err)
                    elif partial_hash is not None:
                        save_batch.append((file_id, partial_hash, full_hash, dev, ino))
                
                if save_batch:
                    self._save_hashes_batch(save_batch)
                
                processed_count += len(batch_items)
                if progress_callback:
                    if progress_callback(processed_count, total_total) is False:
                        return processed_count

        # Step 2: Compute full hashes for files with partial hash collisions
        logger.info("Found %d files needing full hash.", total_full)

        processed_full = 0
        with ThreadPoolExecutor(max_workers=self.worker_count) as executor:
            while True:
                batch_items = self._get_files_needing_full_hash_batch(self.batch_size)
                if not batch_items:
                    break
                
                results = list(executor.map(process_full, batch_items))
                
                save_batch = []
                for file_id, full_hash, dev, ino, err in results:
                    if err is not None:
                        logger.warning("Failed to compute full hash: %s", err)
                    elif full_hash is not None:
                        save_batch.append((file_id, full_hash, dev, ino))
                
                if save_batch:
                    self._save_full_hashes_batch(save_batch)
                
                processed_full += len(batch_items)
                if progress_callback:
                    if progress_callback(processed_count + processed_full, total_total) is False:
                        return processed_count + processed_full

        return processed_count + processed_full

    def _get_count_needing_partial_hash(self) -> int:
        """Count active files with size collisions that don't have a partial hash."""
        cursor = self.connection.execute(
            """
            SELECT COUNT(*)
            FROM files f
            WHERE f.is_missing = 0
              AND f.size_bytes > 0
              AND f.size_bytes IN (
                  SELECT size_bytes FROM files WHERE is_missing = 0 GROUP BY size_bytes HAVING COUNT(*) > 1
              )
              AND f.id NOT IN (
                  SELECT file_id FROM hashes WHERE partial_hash IS NOT NULL
              )
            """
        )
        return cursor.fetchone()[0]

    def _get_files_needing_partial_hash_batch(self, limit: int) -> list[tuple[int, str, int]]:
        """Find active files with size collisions that don't have a partial hash, up to limit."""
        cursor = self.connection.execute(
            """
            SELECT f.id, f.canonical_path, f.size_bytes
            FROM files f
            WHERE f.is_missing = 0
              AND f.size_bytes > 0
              AND f.size_bytes IN (
                  SELECT size_bytes FROM files WHERE is_missing = 0 GROUP BY size_bytes HAVING COUNT(*) > 1
              )
              AND f.id NOT IN (
                  SELECT file_id FROM hashes WHERE partial_hash IS NOT NULL
              )
            LIMIT ?
            """,
            (limit,)
        )
        return [(row[0], row[1], row[2]) for row in cursor.fetchall()]

    def _get_count_needing_full_hash(self) -> int:
        """Count active files with partial hash collisions that don't have a full hash."""
        cursor = self.connection.execute(
            """
            SELECT COUNT(*)
            FROM files f
            JOIN hashes h ON f.id = h.file_id
            WHERE f.is_missing = 0
              AND h.partial_hash IS NOT NULL
              AND (f.size_bytes, h.partial_hash) IN (
                  SELECT f2.size_bytes, h2.partial_hash
                  FROM files f2
                  JOIN hashes h2 ON f2.id = h2.file_id
                  WHERE f2.is_missing = 0 AND h2.partial_hash IS NOT NULL
                  GROUP BY f2.size_bytes, h2.partial_hash
                  HAVING COUNT(*) > 1
              )
              AND h.full_hash IS NULL
            """
        )
        return cursor.fetchone()[0]

    def _get_files_needing_full_hash_batch(self, limit: int) -> list[tuple[int, str]]:
        """Find active files with partial hash collisions that don't have a full hash, up to limit."""
        cursor = self.connection.execute(
            """
            SELECT f.id, f.canonical_path
            FROM files f
            JOIN hashes h ON f.id = h.file_id
            WHERE f.is_missing = 0
              AND h.partial_hash IS NOT NULL
              AND (f.size_bytes, h.partial_hash) IN (
                  SELECT f2.size_bytes, h2.partial_hash
                  FROM files f2
                  JOIN hashes h2 ON f2.id = h2.file_id
                  WHERE f2.is_missing = 0 AND h2.partial_hash IS NOT NULL
                  GROUP BY f2.size_bytes, h2.partial_hash
                  HAVING COUNT(*) > 1
              )
              AND h.full_hash IS NULL
            LIMIT ?
            """,
            (limit,)
        )
        return [(row[0], row[1]) for row in cursor.fetchall()]

    def _compute_partial_hash(self, path_str: str, size_bytes: int) -> tuple[str, str | None, int | None, int | None]:
        """Compute the MD5 hash of the first chunk."""
        path = Path(path_str)
        with open(path, "rb") as f:
            stat_result = os.fstat(f.fileno())
            chunk = f.read(self.hash_chunk_size)
            
        hasher = hashlib.md5()
        hasher.update(chunk)
        partial_hash = hasher.hexdigest()

        dev = _coerce_optional_int(getattr(stat_result, "st_dev", None))
        ino = _coerce_optional_int(getattr(stat_result, "st_ino", None))

        if size_bytes <= self.hash_chunk_size:
            return partial_hash, partial_hash, dev, ino
        return partial_hash, None, dev, ino

    def _compute_full_hash(self, path_str: str) -> tuple[str, int | None, int | None]:
        """Compute the full MD5 hash of a file by reading it in chunks."""
        path = Path(path_str)
        hasher = hashlib.md5()
        with open(path, "rb") as f:
            stat_result = os.fstat(f.fileno())
            while True:
                chunk = f.read(self.hash_chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
        dev = _coerce_optional_int(getattr(stat_result, "st_dev", None))
        ino = _coerce_optional_int(getattr(stat_result, "st_ino", None))
        return hasher.hexdigest(), dev, ino

    def _save_hashes_batch(self, batch: list[tuple[int, str, str | None, int | None, int | None]]) -> None:
        """Save a batch of partial (and potentially full) hashes in a transaction."""
        with self.connection:
            for file_id, partial_hash, full_hash, dev, ino in batch:
                # Update files with real device and inode
                self.connection.execute(
                    "UPDATE files SET device_id = ?, file_id = ? WHERE id = ?",
                    (dev, ino, file_id),
                )
                # Check/insert hash
                cursor = self.connection.execute(
                    "SELECT id FROM hashes WHERE file_id = ?", (file_id,)
                )
                row = cursor.fetchone()
                if row:
                    self.connection.execute(
                        "UPDATE hashes SET partial_hash = ?, full_hash = ? WHERE file_id = ?",
                        (partial_hash, full_hash, file_id),
                    )
                else:
                    self.connection.execute(
                        "INSERT INTO hashes (file_id, partial_hash, full_hash) VALUES (?, ?, ?)",
                        (file_id, partial_hash, full_hash),
                    )

    def _save_full_hashes_batch(self, batch: list[tuple[int, str, int | None, int | None]]) -> None:
        """Save a batch of full hashes in a transaction."""
        with self.connection:
            for file_id, full_hash, dev, ino in batch:
                # Update files with real device and inode
                self.connection.execute(
                    "UPDATE files SET device_id = ?, file_id = ? WHERE id = ?",
                    (dev, ino, file_id),
                )
                self.connection.execute(
                    "UPDATE hashes SET full_hash = ? WHERE file_id = ?",
                    (full_hash, file_id),
                )
