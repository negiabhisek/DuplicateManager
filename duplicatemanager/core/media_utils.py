"""Media utilities for metadata extraction and perceptual hashing of images and videos.

Supports Pillow for images and OpenCV for videos, with graceful fallbacks.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps
from PIL.ExifTags import TAGS

logger = logging.getLogger(__name__)

# Try importing cv2 and imagehash. If they are missing, we degrade gracefully.
try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import imagehash
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False

# Try importing pillow_heif to support HEIC/HEIF images
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIF_AVAILABLE = True
except ImportError:
    HEIF_AVAILABLE = False


def extract_image_metadata(path: str | Path) -> dict[str, Any]:
    """Extract dimensions, EXIF datetime, camera model, and orientation from an image."""
    try:
        with Image.open(path) as img:
            width, height = img.size
            orientation = None
            camera_model = None
            exif_datetime = None
            
            exif = img.getexif()
            if exif:
                # Orientation tag ID is 274
                orientation = exif.get(274)
                # Model tag ID is 272
                camera_model = exif.get(272)
                if camera_model:
                    camera_model = str(camera_model).strip()
                # DateTimeOriginal (36867) or DateTime (306)
                exif_datetime = exif.get(36867) or exif.get(306)
                if exif_datetime:
                    exif_datetime = str(exif_datetime).strip()
                    
            return {
                "width": width,
                "height": height,
                "orientation": orientation,
                "camera_model": camera_model,
                "exif_datetime": exif_datetime,
            }
    except Exception as e:
        logger.warning("Failed to extract image metadata for %s: %s", path, e)
        return {}


def load_orientation_corrected_image(path: str | Path) -> Image.Image | None:
    """Load an image and transpose it according to EXIF orientation."""
    try:
        img = Image.open(path)
        # ImageOps.exif_transpose transposes the image according to its EXIF orientation tag
        corrected_img = ImageOps.exif_transpose(img)
        return corrected_img
    except Exception as e:
        logger.warning("Failed to load orientation-corrected image %s: %s", path, e)
        return None


def compute_image_perceptual_hashes(path: str | Path) -> str | None:
    """Compute 8 dihedral phashes of an image, returned as comma-separated hex strings."""
    if not IMAGEHASH_AVAILABLE:
        return None
        
    img = load_orientation_corrected_image(path)
    if img is None:
        return None
        
    try:
        # Define the 8 dihedral transformations
        transforms = [
            lambda im: im,
            lambda im: im.rotate(90, expand=True),
            lambda im: im.rotate(180, expand=True),
            lambda im: im.rotate(270, expand=True),
            lambda im: im.transpose(Image.FLIP_LEFT_RIGHT),
            lambda im: im.transpose(Image.FLIP_TOP_BOTTOM),
            lambda im: im.transpose(Image.TRANSPOSE),
            lambda im: im.transpose(Image.TRANSVERSE),
        ]
        
        hashes = []
        for t in transforms:
            transformed = t(img)
            h = imagehash.phash(transformed)
            hashes.append(str(h))
            
        return ",".join(hashes)
    except Exception as e:
        logger.warning("Failed to compute image perceptual hashes for %s: %s", path, e)
        return None


def extract_video_metadata(path: str | Path) -> dict[str, Any]:
    """Extract duration, resolution, codec, and bitrate from a video file."""
    if not OPENCV_AVAILABLE:
        logger.warning("OpenCV is not available; skipping video metadata extraction for %s", path)
        return {}
        
    cap = cv2.VideoCapture(os.fspath(path))
    if not cap.isOpened():
        logger.warning("OpenCV failed to open video file: %s", path)
        return {}
        
    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        duration = 0.0
        if fps > 0:
            duration = total_frames / fps
            
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = ""
        if fourcc > 0:
            try:
                codec = "".join([chr((fourcc >> (8 * i)) & 0xFF) for i in range(4)]).strip()
            except Exception:
                codec = "unknown"
                
        bitrate = int(cap.get(cv2.CAP_PROP_BITRATE)) if cap.get(cv2.CAP_PROP_BITRATE) > 0 else 0
        
        return {
            "width": width,
            "height": height,
            "duration_seconds": duration,
            "video_codec": codec,
            "video_bitrate": bitrate,
        }
    except Exception as e:
        logger.warning("Failed to extract video metadata for %s: %s", path, e)
        return {}
    finally:
        cap.release()


def compute_video_frame_hashes(path: str | Path) -> str | None:
    """Extract representative frame hashes at 20%, 50%, and 80% positions."""
    if not OPENCV_AVAILABLE or not IMAGEHASH_AVAILABLE:
        return None
        
    cap = cv2.VideoCapture(os.fspath(path))
    if not cap.isOpened():
        return None
        
    try:
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            return None
            
        percentages = [0.2, 0.5, 0.8]
        hashes = []
        
        for p in percentages:
            frame_idx = int(total_frames * p)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if ret and frame is not None:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(frame_rgb)
                h = imagehash.phash(pil_img)
                hashes.append(str(h))
                
        if not hashes:
            return None
            
        return ",".join(hashes)
    except Exception as e:
        logger.warning("Failed to compute video frame hashes for %s: %s", path, e)
        return None
    finally:
        cap.release()
