"""Unit and integration tests for visual similarity detection and metadata extraction."""

import os
import sqlite3
from pathlib import Path
import pytest
from PIL import Image

from duplicatemanager.persistence import initialize_database, FolderRecord
from duplicatemanager.core.filesystem import FileIdentity
from duplicatemanager.persistence.operations import create_scan_session, upsert_file_record
from duplicatemanager.core.media_utils import (
    OPENCV_AVAILABLE,
    extract_image_metadata,
    load_orientation_corrected_image,
    compute_image_perceptual_hashes,
    extract_video_metadata,
    compute_video_frame_hashes,
)
from duplicatemanager.core.similar_media import (
    SimilarIndexer,
    SimilarGroupingEngine,
    calculate_image_similarity,
    calculate_video_similarity,
    hamming_distance,
)

if OPENCV_AVAILABLE:
    import cv2
    import numpy as np


@pytest.fixture
def temp_db_conn(tmp_path) -> sqlite3.Connection:
    """Create an isolated test database connection."""
    db_path = tmp_path / "test_similar_db.sqlite"
    bootstrap = initialize_database(db_path)
    assert bootstrap.integrity_ok is True
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


def create_dummy_image(path: Path, color: str = "red", rotate_angle: int = 0) -> None:
    """Helper to create a dummy image with optional rotation and distinct patterns."""
    if color == "red":
        img = Image.new("RGB", (150, 100), color="black")
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, 140, 90], fill="red")
    elif color == "green":
        img = Image.new("RGB", (150, 100), color="white")
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.ellipse([20, 20, 130, 80], fill="green")
    else:
        img = Image.new("RGB", (150, 100), color="blue")
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([50, 0, 100, 100], fill="yellow")
        
    if rotate_angle:
        img = img.rotate(rotate_angle, expand=True)
    img.save(path)


def create_dummy_video(path: Path, width: int = 120, height: int = 80, fps: int = 10, duration_sec: float = 1.5) -> None:
    """Helper to create a simple dummy video using OpenCV."""
    if not OPENCV_AVAILABLE:
        # Create empty file as fallback
        path.write_bytes(b"dummy video data")
        return
        
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (width, height))
    try:
        for i in range(int(fps * duration_sec)):
            frame = np.ones((height, width, 3), dtype=np.uint8) * 255
            # Draw a moving rectangle to create change
            cv2.rectangle(frame, (i * 2, 10), (i * 2 + 15, 30), (0, 255, 0), -1)
            writer.write(frame)
    finally:
        writer.release()


def test_hamming_distance():
    """Verify raw Hamming distance calculations."""
    h1 = "0000000000000000"
    h2 = "000000000000000f"  # last 4 bits differ
    assert hamming_distance(h1, h2) == 4
    
    h3 = "ffffffffffffffff"
    assert hamming_distance(h1, h3) == 64
    
    # Handle invalid cases gracefully
    assert hamming_distance("xyz", "def") == 64


def test_image_metadata_extraction(tmp_path):
    """Verify Pillow image metadata and orientation-corrected loading."""
    img_path = tmp_path / "test_image.jpg"
    create_dummy_image(img_path, color="blue")
    
    meta = extract_image_metadata(img_path)
    assert meta["width"] == 150
    assert meta["height"] == 100
    
    # Test EXIF orientation transposing
    img_corrected = load_orientation_corrected_image(img_path)
    assert img_corrected is not None
    assert img_corrected.size == (150, 100)


def test_image_perceptual_hashes(tmp_path):
    """Verify image phashes and dihedral rotations/flips."""
    img_path = tmp_path / "original.png"
    create_dummy_image(img_path, color="red")
    
    hashes_str = compute_image_perceptual_hashes(img_path)
    assert hashes_str is not None
    
    hashes = hashes_str.split(",")
    assert len(hashes) == 8  # 8 dihedral transformations


def test_image_similarity_rotated_flipped(tmp_path):
    """Verify visual similarity is robust to rotations and flips."""
    p1 = tmp_path / "img1.png"
    p2 = tmp_path / "img1_rot90.png"
    p3 = tmp_path / "img_different.png"
    
    create_dummy_image(p1, color="red")
    create_dummy_image(p2, color="red", rotate_angle=90)
    create_dummy_image(p3, color="green")
    
    h1 = compute_image_perceptual_hashes(p1)
    h2 = compute_image_perceptual_hashes(p2)
    h3 = compute_image_perceptual_hashes(p3)
    
    # Visual similarity score between identical image and its rotated copy should be high
    score_rotated = calculate_image_similarity(h1, h2)
    assert score_rotated >= 90.0  # Visually extremely similar (same color, simple shape)
    
    # Visual similarity score with different colors should be lower
    score_diff = calculate_image_similarity(h1, h3)
    assert score_diff < 90.0


@pytest.mark.skipif(not OPENCV_AVAILABLE, reason="OpenCV is not available")
def test_video_metadata_and_hashes(tmp_path):
    """Verify OpenCV video metadata extraction and frame phashing."""
    video_path = tmp_path / "test_video.mp4"
    create_dummy_video(video_path, width=160, height=120, fps=10, duration_sec=1.5)
    
    meta = extract_video_metadata(video_path)
    assert meta["width"] == 160
    assert meta["height"] == 120
    assert abs(meta["duration_seconds"] - 1.5) < 0.2
    
    hashes_str = compute_video_frame_hashes(video_path)
    assert hashes_str is not None
    hashes = hashes_str.split(",")
    assert len(hashes) == 3  # 3 representative frames


def test_video_similarity_and_fallback(tmp_path):
    """Verify video similarity comparison and behavior when OpenCV degrades."""
    v1 = tmp_path / "video1.mp4"
    v2 = tmp_path / "video2.mp4"
    
    create_dummy_video(v1, duration_sec=1.0)
    create_dummy_video(v2, duration_sec=1.0)
    
    if OPENCV_AVAILABLE:
        h1 = compute_video_frame_hashes(v1)
        h2 = compute_video_frame_hashes(v2)
        
        score = calculate_video_similarity(h1, h2)
        assert score >= 90.0
    else:
        # Fallback behaviour test when OpenCV is disabled/missing
        meta = extract_video_metadata(v1)
        assert meta == {}
        
        h = compute_video_frame_hashes(v1)
        assert h is None


def test_similar_indexer_and_grouping_engine(temp_db_conn, tmp_path):
    """Integration test checking indexing, similar candidate upsert, and clustering."""
    # 1. Setup folders configuration
    temp_db_conn.execute(
        "INSERT INTO folders (path, role) VALUES (?, ?)",
        (str(tmp_path), "normal")
    )
    
    # 2. Add files to index
    session_id = create_scan_session(temp_db_conn)
    
    p1 = tmp_path / "photo1.jpg"
    p2 = tmp_path / "photo2.jpg"
    p3 = tmp_path / "photo1_rot90.jpg"
    
    create_dummy_image(p1, color="red")
    create_dummy_image(p2, color="green")
    create_dummy_image(p3, color="red", rotate_angle=90)
    
    f1 = FileIdentity(str(p1), str(p1), "vol1", 100, 1000, 1000, 1, 301)
    f2 = FileIdentity(str(p2), str(p2), "vol1", 200, 2000, 2000, 1, 302)
    f3 = FileIdentity(str(p3), str(p3), "vol1", 100, 3000, 3000, 1, 303)
    
    id1 = upsert_file_record(temp_db_conn, f1, session_id)
    id2 = upsert_file_record(temp_db_conn, f2, session_id)
    id3 = upsert_file_record(temp_db_conn, f3, session_id)
    temp_db_conn.commit()
    
    # Run indexer
    indexer = SimilarIndexer(temp_db_conn)
    indexed_count = indexer.index_metadata_and_hashes()
    assert indexed_count == 3
    
    # Check database fields are written
    row = temp_db_conn.execute("SELECT width, height, perceptual_hash FROM files WHERE id = ?", (id1,)).fetchone()
    assert row["width"] == 150
    assert row["height"] == 100
    assert row["perceptual_hash"] is not None
    
    # Compute similarity candidates
    candidates_count = indexer.compute_similar_candidates(base_threshold=50.0)
    assert candidates_count >= 1
    
    # Run clustering engine
    engine = SimilarGroupingEngine(temp_db_conn)
    clusters = engine.get_similar_clusters(threshold=75.0)
    
    # Expecting p1 (id1) and p3 (id3) to be clustered together as visually similar
    assert len(clusters) == 1
    cluster = clusters[0]
    cluster_ids = {cf.file_id for cf in cluster.all_files}
    assert id1 in cluster_ids
    assert id3 in cluster_ids
    assert id2 not in cluster_ids
    
    # Test Ignore/Mark as Not Similar
    engine.ignore_similarity_pair(id1, id3)
    clusters_after_ignore = engine.get_similar_clusters(threshold=75.0)
    assert len(clusters_after_ignore) == 0


def test_similar_indexer_concurrency_and_chunking(temp_db_conn, tmp_path):
    """Verify concurrency and progress callback controls for SimilarIndexer."""
    temp_db_conn.execute(
        "INSERT INTO folders (path, role) VALUES (?, ?)",
        (str(tmp_path), "normal")
    )
    
    session_id = create_scan_session(temp_db_conn)
    
    p1 = tmp_path / "photo1.jpg"
    p2 = tmp_path / "photo2.jpg"
    create_dummy_image(p1, color="red")
    create_dummy_image(p2, color="red", rotate_angle=90)
    
    f1 = FileIdentity(str(p1), str(p1), "vol1", 100, 1000, 1000, 1, 301)
    f2 = FileIdentity(str(p2), str(p2), "vol1", 100, 2000, 2000, 1, 302)
    
    id1 = upsert_file_record(temp_db_conn, f1, session_id)
    id2 = upsert_file_record(temp_db_conn, f2, session_id)
    temp_db_conn.commit()
    
    # Test indexer with multiple workers and throttling delay
    indexer = SimilarIndexer(temp_db_conn, batch_size=1, worker_count=2, throttle_delay=0.02)
    indexed_count = indexer.index_metadata_and_hashes()
    assert indexed_count == 2
    
    # Compute similarity candidates with a progress callback
    called_back = False
    def progress(step, total):
        nonlocal called_back
        called_back = True
        return True
        
    candidates_count = indexer.compute_similar_candidates(base_threshold=50.0, progress_callback=progress)
    assert candidates_count >= 1
    assert called_back is True

