"""Visual similarity detection engine for photos and videos.

Implements pairwise similarity comparisons, database persistence, and Union-Find clustering.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from pathlib import Path
from typing import NamedTuple

from duplicatemanager.core.media_utils import (
    IMAGEHASH_AVAILABLE,
    OPENCV_AVAILABLE,
    extract_image_metadata,
    compute_image_perceptual_hashes,
    extract_video_metadata,
    compute_video_frame_hashes,
)

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tiff", ".bmp", ".gif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".3gp"}


class SimilarCandidateFile(NamedTuple):
    """Represents a single file within a visual similarity cluster."""

    file_id: int
    canonical_path: str
    display_path: str
    folder_role: str | None
    is_protected: bool
    priority: int
    width: int | None
    height: int | None
    exif_datetime: str | None
    camera_model: str | None
    orientation: int | None
    duration_seconds: float | None
    video_codec: str | None
    video_bitrate: int | None


class SimilarCluster(NamedTuple):
    """A group of visually similar file candidates and their pairwise similarity scores."""

    cluster_id: int
    all_files: list[SimilarCandidateFile]
    # Mapping of (file_id_1, file_id_2) -> similarity_score (where file_id_1 < file_id_2)
    scores: dict[tuple[int, int], float]


def hamming_distance(h1: str, h2: str) -> int:
    """Compute Hamming distance between two hex hash strings of equal length."""
    try:
        val1 = int(h1, 16)
        val2 = int(h2, 16)
        return bin(val1 ^ val2).count("1")
    except (ValueError, TypeError):
        return 64  # Maximum difference for 64-bit hashes


def calculate_image_similarity(h1_csv: str, h2_csv: str) -> float:
    """Compute visual similarity score between two images across rotated/flipped variants."""
    try:
        h1_list = h1_csv.split(",")
        h2_list = h2_csv.split(",")
        if not h1_list or not h2_list:
            return 0.0
            
        # Standard phash is 64-bit, so max hamming distance is 64.
        # We compare all 8 rotations/flips of image A (h1_list) against the base of image B (h2_list[0])
        h2_base = h2_list[0]
        min_dist = min(hamming_distance(h1, h2_base) for h1 in h1_list)
        
        return float((64 - min_dist) / 64 * 100)
    except Exception as e:
        logger.debug("Failed to calculate image similarity: %s", e)
        return 0.0


def calculate_video_similarity(h1_csv: str, h2_csv: str) -> float:
    """Compute visual similarity score between two videos based on average frame hash distances."""
    try:
        h1_list = h1_csv.split(",")
        h2_list = h2_csv.split(",")
        if not h1_list or not h2_list:
            return 0.0
            
        distances = [hamming_distance(h1, h2) for h1, h2 in zip(h1_list, h2_list)]
        if not distances:
            return 0.0
            
        avg_dist = sum(distances) / len(distances)
        return float((64 - avg_dist) / 64 * 100)
    except Exception as e:
        logger.debug("Failed to calculate video similarity: %s", e)
        return 0.0


from concurrent.futures import ThreadPoolExecutor
import time


class SimilarIndexer:
    """Handles extracting media metadata/hashes and computing pairwise similarity scores."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        batch_size: int = 100,
        worker_count: int = 1,
        throttle_delay: float = 0.0,
    ) -> None:
        self.connection = connection
        self.batch_size = batch_size
        self.worker_count = max(1, worker_count)
        self.throttle_delay = max(0.0, throttle_delay)

    def index_metadata_and_hashes(self, progress_callback=None) -> int:
        """Extract metadata and hashes for all active files that have not been processed yet."""
        total = self._get_count_needing_metadata()
        processed = 0

        logger.info("Found %d files needing media metadata extraction.", total)
        if total == 0:
            return 0

        # Thread pool wrapper for metadata extraction
        def process_metadata(item):
            file_id, path_str = item
            ext = os.path.splitext(path_str)[1].lower()

            width = -1
            height = -1
            exif_datetime = None
            camera_model = None
            orientation = None
            duration_seconds = None
            video_codec = None
            video_bitrate = None
            perceptual_hash = None
            video_frame_hashes = None

            if self.throttle_delay > 0:
                time.sleep(self.throttle_delay)

            try:
                if ext in IMAGE_EXTENSIONS:
                    meta = extract_image_metadata(path_str)
                    if meta:
                        width = meta.get("width", -1)
                        height = meta.get("height", -1)
                        exif_datetime = meta.get("exif_datetime")
                        camera_model = meta.get("camera_model")
                        orientation = meta.get("orientation")
                        perceptual_hash = compute_image_perceptual_hashes(path_str)
                elif ext in VIDEO_EXTENSIONS:
                    meta = extract_video_metadata(path_str)
                    if meta:
                        width = meta.get("width", -1)
                        height = meta.get("height", -1)
                        duration_seconds = meta.get("duration_seconds", 0.0)
                        video_codec = meta.get("video_codec")
                        video_bitrate = meta.get("video_bitrate")
                        video_frame_hashes = compute_video_frame_hashes(path_str)
            except Exception as e:
                logger.warning("Failed extracting media metadata/hashes for %s: %s", path_str, e)

            # Insert metadata (even if failed/unsupported, mark as width=-1 so we don't retry)
            return (
                width, height, exif_datetime, camera_model, orientation,
                duration_seconds, video_codec, video_bitrate,
                perceptual_hash, video_frame_hashes, file_id
            )

        with ThreadPoolExecutor(max_workers=self.worker_count) as executor:
            while True:
                batch_items = self._get_files_needing_metadata_batch(self.batch_size)
                if not batch_items:
                    break
                
                results = list(executor.map(process_metadata, batch_items))
                
                if results:
                    self._save_metadata_batch(results)
                
                processed += len(batch_items)
                if progress_callback:
                    if progress_callback(processed, total) is False:
                        return processed

        return processed

    def _get_count_needing_metadata(self) -> int:
        """Count active files that don't have media metadata yet."""
        cursor = self.connection.execute(
            """
            SELECT COUNT(*) FROM files 
            WHERE is_missing = 0 
              AND width IS NULL 
              AND duration_seconds IS NULL
            """
        )
        return cursor.fetchone()[0]

    def _get_files_needing_metadata_batch(self, limit: int) -> list[tuple[int, str]]:
        """Get batch of files needing metadata, up to limit."""
        cursor = self.connection.execute(
            """
            SELECT id, canonical_path FROM files 
            WHERE is_missing = 0 
              AND width IS NULL 
              AND duration_seconds IS NULL
            LIMIT ?
            """,
            (limit,)
        )
        return [(row[0], row[1]) for row in cursor.fetchall()]

    def _save_metadata_batch(self, batch: list[tuple]) -> None:
        """Update files table with extracted metadata/hashes in a transaction."""
        with self.connection:
            self.connection.executemany(
                """
                UPDATE files
                SET width = ?,
                    height = ?,
                    exif_datetime = ?,
                    camera_model = ?,
                    orientation = ?,
                    duration_seconds = ?,
                    video_codec = ?,
                    video_bitrate = ?,
                    perceptual_hash = ?,
                    video_frame_hashes = ?
                WHERE id = ?
                """,
                batch
            )

    def compute_similar_candidates(self, base_threshold: float = 50.0, progress_callback=None) -> int:
        """Compute and persist visual similarity candidate pairs below the base threshold."""
        # 1. Clear old similar candidates involving files that are missing
        with self.connection:
            self.connection.execute(
                """
                DELETE FROM similar_candidates 
                WHERE file_id_1 IN (SELECT id FROM files WHERE is_missing = 1)
                   OR file_id_2 IN (SELECT id FROM files WHERE is_missing = 1)
                """
            )

        # 2. Fetch active images with perceptual hashes
        cursor = self.connection.execute(
            """
            SELECT id, perceptual_hash FROM files 
            WHERE is_missing = 0 AND perceptual_hash IS NOT NULL
            """
        )
        images = []
        for row in cursor.fetchall():
            file_id = row["id"]
            hash_str = row["perceptual_hash"]
            try:
                h_ints = [int(h, 16) for h in hash_str.split(",") if h]
                if h_ints:
                    images.append((file_id, h_ints))
            except Exception:
                pass
        
        # 3. Fetch active videos with frame hashes and duration
        cursor = self.connection.execute(
            """
            SELECT id, video_frame_hashes, duration_seconds FROM files 
            WHERE is_missing = 0 AND video_frame_hashes IS NOT NULL
            """
        )
        videos = []
        for row in cursor.fetchall():
            file_id = row["id"]
            hash_str = row["video_frame_hashes"]
            dur = row["duration_seconds"] or 0.0
            try:
                h_ints = [int(h, 16) for h in hash_str.split(",") if h]
                if h_ints:
                    videos.append((file_id, h_ints, dur))
            except Exception:
                pass

        similar_pairs = []
        total_steps = (len(images) * (len(images) - 1)) // 2 + (len(videos) * (len(videos) - 1)) // 2
        step = 0

        # Pairwise compare images using integer XOR Hamming Distance
        for i in range(len(images)):
            id_1, hashes_1 = images[i]
            for j in range(i + 1, len(images)):
                id_2, hashes_2 = images[j]
                
                h2_base = hashes_2[0]
                min_dist = min(bin(h1 ^ h2_base).count("1") for h1 in hashes_1)
                score = float((64 - min_dist) / 64 * 100)
                
                if score >= base_threshold:
                    file_id_1, file_id_2 = min(id_1, id_2), max(id_1, id_2)
                    similar_pairs.append((file_id_1, file_id_2, score))

                step += 1
                if progress_callback and (step % 100 == 0 or step == total_steps):
                    if progress_callback(step, total_steps) is False:
                        break

        # Pairwise compare videos
        for i in range(len(videos)):
            id_1, hashes_1, dur_1 = videos[i]
            for j in range(i + 1, len(videos)):
                id_2, hashes_2, dur_2 = videos[j]
                
                dur_diff = abs(dur_1 - dur_2)
                if dur_diff <= 5.0:
                    min_len = min(len(hashes_1), len(hashes_2))
                    if min_len > 0:
                        distances = [bin(h1 ^ h2).count("1") for h1, h2 in zip(hashes_1[:min_len], hashes_2[:min_len])]
                        avg_dist = sum(distances) / len(distances)
                        score = float((64 - avg_dist) / 64 * 100)
                        
                        if score >= base_threshold:
                            file_id_1, file_id_2 = min(id_1, id_2), max(id_1, id_2)
                            similar_pairs.append((file_id_1, file_id_2, score))

                step += 1
                if progress_callback and (step % 100 == 0 or step == total_steps):
                    if progress_callback(step, total_steps) is False:
                        break

        # Save to database
        if similar_pairs:
            with self.connection:
                for f1, f2, score in similar_pairs:
                    cursor = self.connection.execute(
                        "SELECT status FROM similar_candidates WHERE file_id_1 = ? AND file_id_2 = ?",
                        (f1, f2)
                    )
                    row = cursor.fetchone()
                    if row:
                        if row["status"] != "ignored":
                            self.connection.execute(
                                "UPDATE similar_candidates SET similarity_score = ? WHERE file_id_1 = ? AND file_id_2 = ?",
                                (score, f1, f2)
                            )
                    else:
                        self.connection.execute(
                            "INSERT INTO similar_candidates (file_id_1, file_id_2, similarity_score) VALUES (?, ?, ?)",
                            (f1, f2, score)
                        )

        return len(similar_pairs)


class SimilarGroupingEngine:
    """Clusters similar candidate pairs into visual similarity groups."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def get_similar_clusters(self, threshold: float = 75.0) -> list[SimilarCluster]:
        """Query similar candidates above the threshold, cluster them, and return SimilarClusters."""
        # 1. Query candidate pairs (excluding status = 'ignored')
        cursor = self.connection.execute(
            """
            SELECT file_id_1, file_id_2, similarity_score 
            FROM similar_candidates 
            WHERE similarity_score >= ? AND status != 'ignored'
            """,
            (threshold,)
        )
        pairs = cursor.fetchall()
        if not pairs:
            return []

        # 2. Build connected components (Union-Find)
        parent = {}

        def find(i):
            if parent[i] == i:
                return i
            parent[i] = find(parent[i])
            return parent[i]

        def union(i, j):
            root_i = find(i)
            root_j = find(j)
            if root_i != root_j:
                parent[root_i] = root_j

        for r in pairs:
            f1, f2 = r["file_id_1"], r["file_id_2"]
            if f1 not in parent:
                parent[f1] = f1
            if f2 not in parent:
                parent[f2] = f2
            union(f1, f2)

        clusters_map: dict[int, list[int]] = {}
        for node in parent:
            root = find(node)
            if root not in clusters_map:
                clusters_map[root] = []
            clusters_map[root].append(node)

        # 3. Fetch detailed file information for clustered files
        clusters = []
        cluster_counter = 1

        for root_id, file_ids in clusters_map.items():
            if len(file_ids) < 2:
                continue

            # Query details for all files in this cluster
            placeholder = ",".join("?" for _ in file_ids)
            cursor = self.connection.execute(
                f"""
                SELECT f.id, f.canonical_path, f.display_path, f.width, f.height, 
                       f.exif_datetime, f.camera_model, f.orientation,
                       f.duration_seconds, f.video_codec, f.video_bitrate,
                       folders.role AS folder_role, folders.is_protected, folders.priority
                FROM files f
                LEFT JOIN folders ON folders.path = (
                    SELECT path FROM folders 
                    WHERE f.canonical_path = folders.path 
                       OR f.canonical_path LIKE (folders.path || '/%')
                       OR f.canonical_path LIKE (folders.path || '\\%')
                    ORDER BY length(path) DESC LIMIT 1
                )
                WHERE f.id IN ({placeholder}) AND f.is_missing = 0
                """,
                file_ids
            )
            rows = cursor.fetchall()
            
            # Map database records to SimilarCandidateFile models
            candidate_files = []
            for row in rows:
                candidate_files.append(
                    SimilarCandidateFile(
                        file_id=row["id"],
                        canonical_path=row["canonical_path"],
                        display_path=row["display_path"],
                        folder_role=row["folder_role"],
                        is_protected=bool(row["is_protected"]) if row["is_protected"] is not None else False,
                        priority=int(row["priority"]) if row["priority"] is not None else 0,
                        width=row["width"],
                        height=row["height"],
                        exif_datetime=row["exif_datetime"],
                        camera_model=row["camera_model"],
                        orientation=row["orientation"],
                        duration_seconds=row["duration_seconds"],
                        video_codec=row["video_codec"],
                        video_bitrate=row["video_bitrate"],
                    )
                )

            if len(candidate_files) < 2:
                # If some files are missing or filtered out, ensure we still have at least 2 files
                continue

            # 4. Extract scores for files in this cluster
            cluster_file_ids = {cf.file_id for cf in candidate_files}
            scores = {}
            for r in pairs:
                f1, f2, score = r["file_id_1"], r["file_id_2"], r["similarity_score"]
                if f1 in cluster_file_ids and f2 in cluster_file_ids:
                    scores[(f1, f2)] = score

            clusters.append(
                SimilarCluster(
                    cluster_id=cluster_counter,
                    all_files=candidate_files,
                    scores=scores
                )
            )
            cluster_counter += 1

        return clusters

    def ignore_similarity_pair(self, file_id_1: int, file_id_2: int) -> None:
        """Mark a specific candidate pair as 'ignored' so it is excluded from future clustering."""
        f1, f2 = min(file_id_1, file_id_2), max(file_id_1, file_id_2)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO similar_candidates (file_id_1, file_id_2, similarity_score, status)
                VALUES (?, ?, 0.0, 'ignored')
                ON CONFLICT(file_id_1, file_id_2) DO UPDATE SET status = 'ignored'
                """,
                (f1, f2)
            )
