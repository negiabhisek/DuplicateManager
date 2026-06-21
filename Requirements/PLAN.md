# DuplicateManager Project Requirements And Build Plan

## Summary
Convert `DuplicateManager.py` from a one-off script into a cross-platform desktop cleanup application using **Python + PySide6/Qt + SQLite**. The app will support exact duplicate cleanup across source, destination, and normal folders; photo and video library scanning; resumable indexing; safe backup/delete workflows; and aggressive similar-media discovery with visual review.

The app must separate **exact duplicates** from **similar media**. Exact duplicates require same size plus full content hash equality. Similar photos/videos are review candidates only and must never be automatically deleted.

Development will happen under `F:\Photos\DuplicateManager`. All requirements and planning artifacts live under `F:\Photos\DuplicateManager\Requirements`.

## Agile Delivery Requirements

- Implementation must proceed phase by phase using Agile-style user stories after requirements are finalized.
- All Agile artifacts must live under `F:\Photos\DuplicateManager\Requirements\Agile`.
- Each user story must be executable independently by the same AI chat, a new AI chat, or a different AI agent/tool.
- Each story file must include:
  - story id and title
  - user value statement
  - scope and non-scope
  - required context and source requirement references
  - implementation notes
  - acceptance criteria
  - test expectations
  - dependencies/blockers
  - completion status
  - change log
  - handoff prompt to paste into the next chat/agent
- Agile tracking must include:
  - backlog
  - current sprint/phase
  - completed stories
  - deferred stories
  - requirement changes made mid-implementation
  - plan deviations and rationale
- After each completed user story, produce a clear next-step prompt that can be pasted into the same or a new chat instance.
- Requirements may change mid-implementation. Any such change must update the requirement document and relevant story files before continuing dependent work.

## Product Requirements

### Core Modes
- **Curated Library Cleanup**
  - User defines folder groups: `Source`, `Destination`, `Normal`, `Excluded`, or custom group names.
  - Detect exact duplicates across:
    - source -> destination
    - source -> source
    - destination -> destination
    - any custom group -> any other group
  - Destination -> destination duplicates must show every duplicate file in the group with thumbnail/preview, full path, metadata, and action controls so the user can choose which copy to keep and which copies to backup/delete.
  - Goal: leave only one chosen keeper per exact duplicate group unless the user explicitly keeps multiple copies.
  - Default keeper policy: configurable rules plus review.
  - Default rules:
    - prefer folders marked "never delete automatically"
    - prefer higher-priority folders
    - prefer non-backup/non-temporary folders
    - prefer oldest original-looking path when priority ties
    - prefer higher resolution/bitrate or richer metadata when available
    - never auto-remove all copies

- **Normal Folder Scan**
  - Quick-start workflow from Dashboard: "Scan a folder now..." opens this mode with a folder picker and minimal setup.
  - User selects one or more folders with no source/destination meaning.
  - App scans recursively and groups exact duplicates within and across the chosen folders.
  - User can review groups, choose keepers, backup selected duplicates, send selected duplicates to trash, permanently delete with extra confirmation, or export a report.

- **Similar Photos And Videos**
  - Aggressive discovery mode for burst shots, same pose, lightly edited photos, and near-identical media.
  - Detect similar photos even when rotated, flipped, slightly cropped, resized, or changed by minor color/contrast edits, within algorithm limits.
  - Extend support to videos by extracting representative frames and video metadata, then grouping near-duplicate or visually similar clips for manual review.
  - Every candidate pair/cluster must show a numeric similarity score, sortable and filterable in the UI.
  - Similarity threshold slider controls what candidates are shown; sorting by score should make the most obvious matches easiest to review first.
  - User chooses keepers and selected removals manually.
  - No automatic deletion from similar-photo or similar-video results.

### Supported Media
- Exact duplicate mode supports all file types by content hash, with first-class UI metadata for photos and videos.
- Similar-media mode supports common image and video formats:
  - Images: JPG/JPEG, PNG, HEIC/HEIF where dependency support is available, WEBP, TIFF, BMP, GIF.
  - Videos: MP4, MOV, M4V, AVI, MKV, WEBM, 3GP where codec/metadata support is available.
- Settings must allow users to include/exclude extensions.
- Unsupported formats should be skipped gracefully and logged with a reason.
- Archive files such as ZIP/RAR/7z/TAR, device nodes, sockets, pipes, and other non-regular files are not recursively inspected.
  - Regular archive files are treated as opaque files for exact-hash duplicate detection.
  - Non-regular filesystem entries are skipped and logged unless a future story explicitly adds support.

## Safety Requirements

### Deletion And Backup
- All destructive operations must support:
  - dry run
  - backup/move mode
  - send to OS trash/recycle bin
  - permanent delete mode
  - final confirmation
  - action log
  - undo for backup/move actions when backup files still exist
- Integrate `send2trash` from v1 for cross-platform trash/recycle behavior.
  - Default delete behavior: send to OS trash/recycle bin where possible.
  - If trash is unavailable or fails, show a clear prompt before permanent delete.
  - Permanent delete requires extra friction, such as typing `DELETE` or checking "I understand these files will not go to the Recycle Bin."
- Bulk operation confirmation must show:
  - number of files affected
  - total size affected
  - number of duplicate/similar groups affected
  - action type: backup, trash, or permanent delete
- Action layer must validate every batch before execution:
  - block any operation that would leave a group with zero keepers
  - block deletion from protected folders unless the user manually overrides per file
  - block action if the selected file path is now missing or changed from the reviewed state

### Backup Handling
- Backup mode must preserve original folder structure under a configured backup root.
- Backup root must be excluded from scans by default.
- Before large backup moves, run a free-space pre-flight check against the backup root.
- If a backup move fails due to permission, no space, path length, or other error:
  - stop processing that group
  - log the error
  - show it in History
  - never proceed to deletion for that file

### Folder Protection
- Folder role and protection are separate concepts.
  - Role answers how the folder participates in scans: `Source`, `Destination`, `Normal`, `Excluded`, or a custom group.
  - Protection answers whether files in the folder can be automatically selected for destructive action.
  - A folder can be both `Source` and protected, or both `Destination` and protected.
- Every included folder can be marked protected: never delete automatically from this folder, regardless of numeric priority.
- `Excluded` folders are not scanned and therefore do not need a protection flag.
- Protected folder behavior is similar to reference-folder systems in mature duplicate tools: protected files can be keepers, but are not auto-selected for removal.
- If a group contains only protected files, the app must require manual selection before any action.

## Cross-Platform Filesystem Requirements

- Target OS: Windows, macOS, and Linux.
- Use a single canonical path representation in the database:
  - resolved absolute path
  - normalized separators
  - normalized case rules where the filesystem is case-insensitive
  - original display path preserved separately for UI
- Path comparison must handle Windows case-insensitivity, macOS/Linux case-sensitive or case-insensitive volumes, UNC/network paths, mounted volumes, and removable drives.
- Detect symlinks, NTFS junctions, and mount points.
  - Default behavior: do not follow directory symlinks/junctions unless enabled.
  - Track visited physical directories where possible to prevent loops and duplicate scanning of the same tree.
  - Symlink/junction loops must not cause infinite recursion.
- Recognize hard links:
  - If multiple paths point to the same physical file on the same volume, treat them as one physical copy for safety.
  - Do not delete multiple hard-linked paths as if they were independent duplicates.
  - Across volumes, treat matching files as independent physical copies.
- Network shares must be supported, but the app should warn that scanning and trash behavior may be slower or less reliable.
- Very long paths must be handled where the OS and Python runtime allow it; failures must be logged, not crash the app.
- Read-only files and permission-denied folders must fail gracefully and be logged.

## Resumability, Persistence, And Database Lifecycle

- Store scan/index state in SQLite under an app data folder by default, configurable in Settings.
- Persist:
  - folder roots, roles, protection state, priority, and exclusion rules
  - canonical path and display path
  - size, mtime, ctime where available
  - device id, inode/file id where available
  - symlink/junction metadata
  - partial hash
  - full hash
  - image metadata: dimensions, EXIF datetime, camera model, orientation
  - video metadata: duration, resolution, codec, bitrate where available
  - perceptual hashes, frame hashes, similarity scores, and cluster ids
  - duplicate groups
  - scan sessions
  - actions taken
  - failures/skipped files
- `ctime` means platform-equivalent creation/metadata-change time:
  - Windows may expose true creation time.
  - Unix-like systems usually expose metadata change time.
  - This value is stored for diagnostics and heuristics, but must not be the sole identity or cache-validity signal.
- Resume behavior:
  - reuse cached hashes when identity, size, and mtime match
  - tolerate small mtime skew from backup tools when size and stronger identity signals match
  - if a file moved/deleted externally, mark it missing instead of failing
  - if a file changed, invalidate stale hashes and rescan that file
  - if folder structure changes, update the database incrementally
  - interrupted scans continue from unprocessed files
- SQLite requirements:
  - schema version table
  - automatic migrations
  - if migration fails, backup the existing database, preserve folder configuration if readable, and rebuild indexes from scratch
  - corruption detection on startup
  - if corruption is detected, prompt the user to rebuild the index after backing up the damaged DB file
  - prune entries for folders removed from the GUI
  - mark missing files first, then prune entries after a configurable retention window
- Transaction requirements:
  - long-running scan/index writes use batch transactions
  - each backup/delete/trash operation batch writes action logs in a transaction
  - action execution should record enough progress to recover after a crash and show partial completion accurately

## Architecture

### Project Shape
- Convert to a package-style project:
  - `DuplicateManager/`
    - `app.py` for GUI entrypoint
    - `core/scanner.py`
    - `core/indexer.py`
    - `core/exact_duplicates.py`
    - `core/similar_media.py`
    - `core/actions.py`
    - `core/persistence.py`
    - `core/filesystem.py`
    - `core/models.py`
    - `ui/` for PySide6 windows, tabs, dialogs, workers
  - `tests/`
  - `pyproject.toml`
  - `README.md`
  - platform launchers, including `RunDuplicateManager.bat` for Windows
- Remove runtime auto-install behavior. Dependencies are declared in `pyproject.toml`.

### Recommended Dependencies
- Required:
  - `PySide6` for GUI
  - `send2trash` for OS trash/recycle behavior
  - `pillow` for image metadata/thumbnails
  - `imagehash` for perceptual hashing
  - `opencv-python` for aggressive visual comparison
  - `numpy`
  - `platformdirs`
  - `rich` for optional CLI/dev diagnostics
- Video support candidates:
  - `opencv-python` for frame extraction
  - `ffmpeg`/`ffprobe` integration if available on PATH
  - optional bundled or user-configured FFmpeg path
- If no usable FFmpeg/OpenCV video support is available:
  - similar-media mode must still work for images
  - video similarity is disabled with a clear notice, or videos fall back to exact-hash-only handling
  - the UI must not imply audio-based or unsupported video similarity
- Standard library:
  - `sqlite3`
  - `hashlib`
  - `shutil`
  - `concurrent.futures`
  - `pathlib`
  - `os.stat`

### Exact Duplicate Engine
- Use streaming, staged indexing:
  - file size
  - physical file identity
  - filename as optimization only
  - partial hash
  - full hash
- Exact duplicate identity is same size plus full content hash equality, excluding paths that are merely hard links to the same physical file.
- Build duplicate groups as `full_hash -> physical files -> paths`.
- Group UI must support all pair types, including destination -> destination.
- Keeper selection uses a rule engine:
  - protected folder state
  - folder priority
  - media metadata
  - path quality
  - user overrides
- Index operations must stream results from SQLite and avoid loading the entire library into RAM.

### Similar Media Engine
- Photos:
  - generate normalized thumbnails honoring EXIF orientation
  - compare perceptual hashes across rotated/flipped variants
  - use OpenCV features/histograms to improve cropped and color-edited detection
  - store similarity score from 0-100
- Videos:
  - extract representative frames at deterministic timestamps
  - compare frame hashes and basic metadata
  - store video similarity score from 0-100
  - similarity is primarily visual, based on frames plus duration/resolution metadata; audio similarity is not a v1 requirement
- Aggressive mode uses looser thresholds to create broader candidate clusters.
- UI must clearly label these as "similar candidates," not confirmed duplicates.

## GUI Requirements

### Main Tabs
- **Dashboard**
  - quick-start "Scan a folder now..."
  - scan status
  - indexed folders
  - total files/images/videos
  - duplicate space estimate
  - similar-media candidate count
  - last scan time
  - resume/continue button

- **Folders**
  - add/remove folders by picker or drag/drop
  - assign role: Source, Destination, Normal, Excluded, or custom group
  - set folder priority for keeper decisions
  - mark "never delete from this folder automatically"
  - choose backup root
  - show warnings for overlaps, missing folders, symlinks/junctions, network shares, and backup-root conflicts

- **Exact Duplicates**
  - duplicate groups table
  - filters: source/source, source/destination, destination/destination, normal scan, all
  - group-wise preview of all files
  - image/video thumbnail or playable/openable preview where possible
  - full path for every duplicate
  - keeper selector and protected-folder indicator
  - columns for size, date, dimensions/duration, folder role, volume, and action status
  - actions: backup selected, send selected to trash, permanent delete selected, export report
  - right-click actions: open file with OS default app and reveal in Explorer/Finder/file manager

- **Similar Photos/Videos**
  - cluster browser
  - sortable/filterable numeric similarity score
  - threshold slider
  - large preview
  - side-by-side comparison
  - metadata panel
  - select keep/delete/backup per item
  - "mark as not similar" option
  - sort by score, date, size, resolution, folder priority
  - right-click actions: open file with OS default app and reveal in Explorer/Finder/file manager

- **History**
  - scan sessions
  - action logs
  - backup locations
  - trash/permanent delete status
  - errors/skipped files
  - undo backup move where possible

- **Settings**
  - cache/database location
  - hash chunk size
  - worker count
  - CPU/disk throttling
  - excluded folders
  - file extensions
  - default action mode
  - keeper rules
  - FFmpeg path if needed
  - persist view preferences, including column visibility, sort order, and window layout

### Progress, Threading, And Responsiveness
- GUI must show:
  - current phase
  - file count processed/remaining
  - ETA
  - current folder/file
  - pause/resume/cancel
- All filesystem, hashing, metadata, thumbnail, and similarity work must happen off the GUI thread.
- Worker communication must use Qt queued signals or a thread-safe task/result queue.
- Cancel should persist progress and leave the database consistent.

## Performance And Resource Requirements

- Must handle at least **300,000 files** without running out of memory on a typical consumer machine.
- Indexing and grouping must stream from SQLite where practical instead of materializing all hashes and paths in memory.
- Worker count must be user-configurable.
- Throttling must allow limiting CPU/disk pressure:
  - cap concurrent workers
  - optionally add small sleeps between batches
  - pause/resume long scans
- Similar-media scans are expected to be heavier than exact duplicate scans; UI must explain this and allow scanning smaller folder sets first.
- Network shares and removable drives should be resumable and tolerant of disconnects.

## Actions And Reports

- Backup action:
  - move selected files to backup root
  - preserve original path structure
  - record original path and backup path
- Trash action:
  - use `send2trash`
  - log failures and fallback prompts
- Permanent delete action:
  - require explicit extra confirmation
  - record deletion in action history
- Reports:
  - CSV and JSON export
  - include duplicate/similar group id, keeper, candidates, paths, hashes, similarity score where applicable, action status, and error status

## Competitive Feature Notes

- dupeGuru has Standard/Music/Picture modes, reference-folder protection, grouped results, fuzzy picture matching, and trash/report workflows. DuplicateManager should match the safety value of reference folders through Protected folders and "never delete automatically."
- Duplicate Photos Fixer Pro has exact/similar modes, matching sliders, rotated/flipped handling, selection rules, protected folders, image/detail views, metadata panels, and Recycle Bin/move choices. DuplicateManager should match these basics while adding resumable SQLite indexing, explicit action history, and curated source/destination semantics.
- Awesome Duplicate Photo Finder style workflows are simple: pick folders, scan, review side-by-side, delete/move. DuplicateManager must keep this entry-level workflow available through Dashboard quick scan.
- Potential future features, not v1 requirements:
  - cloud integrations such as Dropbox, Google Drive, Lightroom, or Photos libraries
  - music duplicate mode based on tags
  - multilingual UI

## Test Plan

- Unit tests:
  - exact duplicate grouping across source/source, source/destination, and destination/destination
  - same-name optimization does not miss renamed duplicates
  - hard links are treated as one physical copy on the same volume
  - cross-volume duplicates are treated as independent files
  - keeper rule selection and protected-folder blocking
  - backup path generation
  - cache invalidation when size/mtime changes
  - small mtime skew handling
  - missing/deleted file handling
  - folder overlap and backup-root exclusion
  - path normalization and case handling
- Integration tests:
  - interrupted scan resumes without rehashing unchanged files
  - normal folder scan detects duplicates within one folder tree
  - curated cleanup detects all supported cross-group duplicate types
  - destination -> destination review offers both paths and blocks zero-keeper actions
  - backup action preserves folder structure
  - trash action uses OS trash where available
  - backup failure stops that group and logs the error
  - changed files are re-indexed
  - removed folders are pruned according to lifecycle settings
  - corrupted DB triggers backup/rebuild flow
- Filesystem tests:
  - symlink/junction loop does not recurse infinitely
  - network share disconnect is logged gracefully
  - read-only file action failure is logged
  - very long paths are handled or logged cleanly
  - permission-denied folders do not crash scans
- Similar-media tests:
  - rotated/flipped photo candidates are detected
  - slightly cropped image candidates are detected where algorithm supports it
  - minor color/contrast edits remain candidates
  - similarity scores are persisted, visible, sortable, and filterable
  - video frame similarity can identify near-duplicate clips in a small fixture
- GUI smoke tests:
  - app launches on Windows/macOS/Linux
  - quick folder scan starts from Dashboard
  - folder add/remove/protect/exclude works
  - scan progress updates without blocking UI
  - exact duplicate groups render thumbnails/paths
  - similar-media review screen loads previews and scores
- Manual acceptance tests:
  - run on a small copied photo/video fixture before real archive
  - verify no keeper group has zero retained files
  - verify protected folders are not auto-selected for deletion
  - verify backup root is excluded from rescans
  - verify external deletion during scan is logged, not fatal

## Assumptions And Defaults

- Target platforms are Windows, macOS, and Linux.
- Initial real archive is `F:\Photos`, but the design must not hardcode Windows paths.
- GUI stack is **PySide6 desktop app**.
- Exact duplicate cleanup uses **rules plus review** by default.
- Similar-photo/video mode starts with **aggressive discovery**, but deletion/backup remains manual.
- SQLite cache is the source of resumability.
- Default delete action is OS trash/recycle bin where possible.
- Permanent delete is available but intentionally high-friction.
- The first implementation should prioritize correctness, resumability, cross-platform filesystem safety, and safe backup/delete over visual polish, then refine the UI.
