"""Core DuplicateManager services."""

from .filesystem import FileIdentity, build_file_identity, canonicalize_path, display_path
from .scanner import ScanError, scan_directory
from .indexer import ExactIndexer
from .exact_duplicates import (
    ExactDuplicateFile,
    ExactDuplicateGroup,
    ExactGroupingEngine,
    PhysicalFileGroup,
    validate_action_batch,
)
from .keeper import KeeperEngine
from .actions import ActionManager, ActionValidationError
from .reports import export_report_csv, export_report_json
from .media_utils import (
    extract_image_metadata,
    load_orientation_corrected_image,
    compute_image_perceptual_hashes,
    extract_video_metadata,
    compute_video_frame_hashes,
)
from .similar_media import SimilarIndexer, SimilarGroupingEngine

__all__ = [
    "FileIdentity",
    "build_file_identity",
    "canonicalize_path",
    "display_path",
    "ScanError",
    "scan_directory",
    "ExactIndexer",
    "ExactDuplicateFile",
    "ExactDuplicateGroup",
    "ExactGroupingEngine",
    "PhysicalFileGroup",
    "validate_action_batch",
    "KeeperEngine",
    "ActionManager",
    "ActionValidationError",
    "export_report_csv",
    "export_report_json",
    "extract_image_metadata",
    "load_orientation_corrected_image",
    "compute_image_perceptual_hashes",
    "extract_video_metadata",
    "compute_video_frame_hashes",
    "SimilarIndexer",
    "SimilarGroupingEngine",
]
