# DuplicateManager Requirements Catalog

This document is the traceable requirement source for Agile planning. Every user story must reference one or more requirement IDs from this file.

Status values:
- `Proposed`: approved for story breakdown, not implemented.
- `Implemented`: completed by one or more user stories.
- `Changed`: modified after story work began.
- `Deferred`: intentionally moved out of current delivery.

Priority values:
- `P0`: foundational or safety-critical.
- `P1`: core v1 feature.
- `P2`: important enhancement.
- `P3`: future or optional.

## 1. Project And Documentation

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-PROJ-001 | P0 | Implemented | Development must happen under `F:\Photos\DuplicateManager`. | Project scaffolding, source code, tests, and app docs are created under this root. |
| REQ-PROJ-002 | P0 | Implemented | All requirements and planning artifacts must live under `F:\Photos\DuplicateManager\Requirements`. | Requirements files are kept in this folder or its subfolders. |
| REQ-PROJ-003 | P0 | Implemented | Agile artifacts must live under `F:\Photos\DuplicateManager\Requirements\Agile`. | Backlog, story files, sprint/phase tracking, and handoff prompts are stored there. |
| REQ-PROJ-004 | P0 | Implemented | Runtime auto-install behavior must be removed. | Dependencies are declared in project metadata, not installed silently at app startup. |
| REQ-PROJ-005 | P1 | Implemented | Platform launchers must be provided where useful, including a Windows launcher. | A launcher equivalent to `RunDuplicateManager.bat` exists for Windows; other platforms use documented commands or launchers. |

## 2. Agile Delivery And Traceability

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-AGILE-001 | P0 | Proposed | Implementation must proceed phase by phase using Agile-style user stories after requirements are finalized. | No broad implementation begins without story breakdown. |
| REQ-AGILE-002 | P0 | Proposed | Each user story must be executable independently by the same chat, a new chat, or a different AI agent/tool. | Story contains enough context and acceptance criteria for independent execution. |
| REQ-AGILE-003 | P0 | Proposed | Each story file must include story id, title, user value, scope, non-scope, source requirement IDs, implementation notes, acceptance criteria, tests, dependencies, status, change log, and handoff prompt. | Story template covers all listed fields. |
| REQ-AGILE-004 | P0 | Proposed | Agile tracking must include backlog, current phase/sprint, completed stories, deferred stories, requirement changes, and plan deviations. | Tracking document is updated as stories move. |
| REQ-AGILE-005 | P0 | Proposed | After each completed user story, produce a next-step prompt that can be pasted into the same or a new chat. | Completion notes include a copy-ready prompt. |
| REQ-AGILE-006 | P0 | Proposed | Requirement changes during implementation must update the requirements document and affected story files before dependent work continues. | Midstream requirement edits are traceable. |
| REQ-AGILE-007 | P0 | Proposed | Every user story must reference requirement IDs from this catalog. | Story coverage matrix can verify that all requirements are mapped. |

## 3. Core Product Modes

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-MODE-001 | P0 | Implemented | The app must separate exact duplicate detection from similar-media detection. | UI and engine label exact duplicates and similar candidates distinctly. |
| REQ-MODE-002 | P0 | Implemented | Exact duplicates require same file size and full content hash equality. | No exact duplicate group is formed only from filename, partial hash, or similarity score. |
| REQ-MODE-003 | P1 | Implemented | Curated Library Cleanup must support folder groups: Source, Destination, Normal, Excluded, and custom groups. | User can configure and persist these groups. |
| REQ-MODE-004 | P1 | Implemented | Curated Library Cleanup must detect source -> destination duplicates. | Duplicate groups can include files from source and destination folders. |
| REQ-MODE-005 | P1 | Implemented | Curated Library Cleanup must detect source -> source duplicates. | Duplicate groups can include multiple files from source folders. |
| REQ-MODE-006 | P1 | Implemented | Curated Library Cleanup must detect destination -> destination duplicates. | Duplicate groups can include multiple files from destination folders. |
| REQ-MODE-007 | P1 | Implemented | Curated Library Cleanup must detect duplicates across custom group combinations. | Groups are not limited to source/destination semantics. |
| REQ-MODE-008 | P0 | Implemented | Exact duplicate cleanup must leave at least one keeper per group unless the user explicitly keeps multiple copies. | Action validation blocks zero-keeper groups. |
| REQ-MODE-009 | P1 | Implemented | Destination -> destination duplicate groups must show every duplicate file with preview, full path, metadata, and keep/backup/delete controls. | User can choose which destination copy to keep. |
| REQ-MODE-010 | P1 | Implemented | Normal Folder Scan must let the user select one or more folders with no source/destination meaning. | Scan detects duplicates within and across selected folders. |
| REQ-MODE-011 | P1 | Implemented | Dashboard must provide a quick-start "Scan a folder now..." workflow for Normal Folder Scan. | User can start simple scan without configuring curated groups. |
| REQ-MODE-012 | P1 | Implemented | Normal Folder Scan must allow review, keeper selection, backup, trash, permanent delete, and report export. | Actions are available after scan results are generated. |
| REQ-MODE-013 | P1 | Implemented | Similar Photos/Videos mode must be review-only for destructive actions. | No automatic deletion/backup is performed from similarity results. |

## 4. Keeper Rules And Folder Protection

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-KEEP-001 | P1 | Implemented | Default exact-duplicate keeper policy must use configurable rules plus review. | User can inspect or override chosen keepers. |
| REQ-KEEP-002 | P1 | Implemented | Keeper rules must prefer protected folders before numeric priority. | Protected copies are not auto-selected for removal. |
| REQ-KEEP-003 | P1 | Implemented | Keeper rules must prefer higher-priority folders after protection rules. | Folder priority affects default keeper choice. |
| REQ-KEEP-004 | P2 | Implemented | Keeper rules should prefer non-backup/non-temporary folders. | Rules can score path quality. |
| REQ-KEEP-005 | P2 | Implemented | Keeper rules should prefer oldest original-looking path when priority ties. | Rule exists and can be disabled or reordered later. |
| REQ-KEEP-006 | P2 | Implemented | Keeper rules should prefer higher resolution/bitrate or richer metadata when available. | Photos/videos use available metadata safely. |
| REQ-KEEP-007 | P0 | Implemented | Folder role and folder protection must be separate concepts. | A folder can be Source + Protected or Destination + Protected. |
| REQ-KEEP-008 | P1 | Implemented | Every included folder can be marked protected / "never delete automatically". | Protection is independent of numeric priority. |
| REQ-KEEP-009 | P0 | Implemented | Excluded folders are not scanned. | Excluded paths produce no file records. |
| REQ-KEEP-010 | P0 | Implemented | If a group contains only protected files, destructive action requires manual selection. | No rule auto-selects files from all-protected groups. |

## 5. Supported Media And File Types

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-MEDIA-001 | P0 | Implemented | Exact duplicate mode must support all regular file types by content hash. | Non-media files can be exact-hash grouped. |
| REQ-MEDIA-002 | P1 | Implemented | Photo and video files must receive first-class UI metadata where available. | Dimensions/duration/resolution/metadata appear in results. |
| REQ-MEDIA-003 | P1 | Implemented | Similar-image mode must support JPG/JPEG, PNG, HEIC/HEIF where available, WEBP, TIFF, BMP, and GIF. | Unsupported image codecs are skipped and logged. |
| REQ-MEDIA-004 | P1 | Implemented | Similar-video mode must support MP4, MOV, M4V, AVI, MKV, WEBM, and 3GP where codec support is available. | Unsupported video codecs are skipped or exact-only. |
| REQ-MEDIA-005 | P1 | Implemented | Settings must allow users to include/exclude file extensions. | Extension filters affect scans. |
| REQ-MEDIA-006 | P0 | Implemented | Unsupported formats must be skipped gracefully and logged with a reason. | Scan does not crash on unsupported media. |
| REQ-MEDIA-007 | P1 | Implemented | Archive files such as ZIP/RAR/7z/TAR must not be recursively inspected. | Archives are treated as opaque files for exact-hash detection. |
| REQ-MEDIA-008 | P0 | Implemented | Device nodes, sockets, pipes, and other non-regular filesystem entries must be skipped and logged unless future support is added. | Scanner avoids unsafe/non-file reads. |

## 6. Similar Media Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-SIM-001 | P1 | Implemented | Similar-media mode must detect burst shots, same pose, lightly edited photos, and near-identical media within algorithm limits. | Candidate clusters are produced for visually similar media. |
| REQ-SIM-002 | P1 | Implemented | Similar-photo detection must handle rotated, flipped, slightly cropped, resized, and minor color/contrast edited images within algorithm limits. | Test fixtures cover these transformations. |
| REQ-SIM-003 | P1 | Implemented | Similar-photo processing must honor EXIF orientation when generating normalized thumbnails. | Rotated camera images compare correctly. |
| REQ-SIM-004 | P1 | Implemented | Similar-photo engine must compare perceptual hashes across rotated/flipped variants. | Rotated/flipped candidates can be found. |
| REQ-SIM-005 | P2 | Implemented | Similar-photo engine should use OpenCV features/histograms to improve cropped and color-edited detection. | OpenCV path improves candidate quality when available. |
| REQ-SIM-006 | P1 | Implemented | Similar-video engine must extract representative frames at deterministic timestamps. | Re-runs produce comparable frame hashes. |
| REQ-SIM-007 | P1 | Implemented | Similar-video comparison must use frame hashes plus duration/resolution metadata. | Video similarity is primarily visual. |
| REQ-SIM-008 | P1 | Implemented | Audio similarity is not a v1 requirement. | UI must not imply audio-based matching. |
| REQ-SIM-009 | P1 | Implemented | Every similar candidate pair/cluster must store a 0-100 similarity score. | Scores persist in SQLite. |
| REQ-SIM-010 | P1 | Implemented | Similar-media UI must show numeric similarity scores and allow sorting/filtering by score. | User can review highest-confidence matches first. |
| REQ-SIM-011 | P1 | Implemented | Similar-media UI must provide a threshold slider. | Slider affects visible candidates. |
| REQ-SIM-012 | P1 | Implemented | Aggressive mode must use looser thresholds to create broader candidate clusters. | More candidates appear than conservative mode would. |
| REQ-SIM-013 | P0 | Implemented | Similar candidates must be labeled as candidates, not confirmed duplicates. | UI avoids unsafe wording. |
| REQ-SIM-014 | P1 | Implemented | If no usable FFmpeg/OpenCV video support is available, image similarity must still work. | Missing video support does not disable image mode. |
| REQ-SIM-015 | P1 | Implemented | If video similarity is unavailable, videos must either be skipped with a clear notice or handled by exact-hash-only fallback. | User sees "video similarity disabled" or equivalent. |

## 7. Destructive Actions And Safety

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-SAFE-001 | P0 | Implemented | All destructive operations must support dry run. | User can preview actions without moving/deleting files. |
| REQ-SAFE-002 | P0 | Implemented | All destructive operations must support backup/move mode. | Selected files can be moved to backup root. |
| REQ-SAFE-003 | P0 | Implemented | All destructive operations must support sending files to OS trash/recycle bin. | `send2trash` integration works where available. |
| REQ-SAFE-004 | P0 | Implemented | Permanent delete mode must exist but require strong confirmation. | Permanent delete is high-friction. |
| REQ-SAFE-005 | P0 | Implemented | Every destructive operation must have final confirmation. | User sees a summary before execution. |
| REQ-SAFE-006 | P0 | Implemented | Every destructive operation must write an action log. | History shows attempted and completed actions. |
| REQ-SAFE-007 | P1 | Implemented | Backup/move actions must support undo when backup files still exist. | User can restore moved files from History. |
| REQ-SAFE-008 | P0 | Implemented | `send2trash` must be integrated from v1 for cross-platform trash/recycle behavior. | Default delete action uses OS trash where possible. |
| REQ-SAFE-009 | P0 | Implemented | If trash is unavailable or fails, app must prompt clearly before permanent delete. | No silent fallback to permanent deletion. |
| REQ-SAFE-010 | P0 | Implemented | Permanent delete confirmation must require extra friction such as typing `DELETE` or checking an explicit irreversible-delete box. | Accidental permanent deletion is guarded. |
| REQ-SAFE-011 | P0 | Implemented | Bulk operation confirmation must show affected file count, total size, affected group count, and action type. | Confirmation dialog contains all values. |
| REQ-SAFE-012 | P0 | Implemented | Action layer must block any operation that would leave a group with zero keepers. | Guard applies even if UI selection/rules are buggy. |
| REQ-SAFE-013 | P0 | Implemented | Action layer must block deletion from protected folders unless manually overridden per file. | Protected folders are not auto-deleted. |
| REQ-SAFE-014 | P0 | Implemented | Action layer must block action if selected file is missing or changed from reviewed state. | Revalidate before moving/deleting. |

## 8. Backup Handling

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-BACKUP-001 | P0 | Implemented | Backup mode must preserve original folder structure under the configured backup root. | Restore path can be inferred from action log. |
| REQ-BACKUP-002 | P0 | Implemented | Backup root must be excluded from scans by default. | Backup files are not rediscovered as duplicates. |
| REQ-BACKUP-003 | P1 | Implemented | Large backup moves must run a free-space pre-flight check. | User is warned before insufficient-space failure. |
| REQ-BACKUP-004 | P0 | Implemented | If backup move fails, stop processing that duplicate/similar group. | Group is not partially unsafe. |
| REQ-BACKUP-005 | P0 | Implemented | Backup failures must be logged and shown in History. | Error includes file path and reason. |
| REQ-BACKUP-006 | P0 | Implemented | If backup fails for a file, app must never proceed to deletion for that file. | Backup and delete are not chained unsafely. |

## 9. Cross-Platform Filesystem Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-FS-001 | P0 | Implemented | Target OS must include Windows, macOS, and Linux. | App avoids Windows-only assumptions. |
| REQ-FS-002 | P0 | Implemented | Database must store a canonical path representation. | Canonical path uses resolved absolute path, normalized separators, and case normalization where appropriate. |
| REQ-FS-003 | P1 | Implemented | Database must preserve original display path separately. | UI can show user-friendly original path. |
| REQ-FS-004 | P0 | Implemented | Path comparison must handle Windows case-insensitivity. | Case variants do not become duplicate records on case-insensitive volumes. |
| REQ-FS-005 | P0 | Implemented | Path comparison must handle macOS/Linux case-sensitive or case-insensitive volumes. | Behavior is based on detected filesystem semantics where practical. |
| REQ-FS-006 | P1 | Implemented | Path handling must support UNC/network paths, mounted volumes, removable drives, and different volume roots. | Scan and identity logic work across volume types. |
| REQ-FS-007 | P0 | Implemented | Scanner must detect symlinks, NTFS junctions, and mount points. | Entries are classified. |
| REQ-FS-008 | P0 | Implemented | Default behavior must not follow directory symlinks/junctions unless enabled. | Prevents accidental duplicate traversal. |
| REQ-FS-009 | P0 | Implemented | Scanner must track visited physical directories where possible. | Same tree is not scanned twice via links. |
| REQ-FS-010 | P0 | Implemented | Symlink/junction loops must not cause infinite recursion. | Loop fixture completes safely. |
| REQ-FS-011 | P0 | Implemented | Hard links on the same volume must be recognized as one physical copy for safety. | Multiple paths to one inode/file id are not treated as independent removable duplicates. |
| REQ-FS-012 | P0 | Implemented | Matching files across different volumes must be treated as independent physical copies. | Cross-volume duplicates can be cleaned independently. |
| REQ-FS-013 | P1 | Implemented | Network shares must be supported with warnings about speed/reliability/trash limitations. | UI surfaces network caution. |
| REQ-FS-014 | P1 | Implemented | Very long paths must be handled where OS/runtime allow; failures must be logged. | Long paths do not crash scan. |
| REQ-FS-015 | P0 | Implemented | Read-only files and permission-denied folders must fail gracefully and be logged. | App continues scanning/actioning other files. |

## 10. Persistence, Resumability, And Database Lifecycle

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-DB-001 | P0 | Implemented | Scan/index state must be stored in SQLite. | Database persists across runs. |
| REQ-DB-002 | P1 | Implemented | SQLite database location must default to app data and be configurable in Settings. | User can choose cache/database path. |
| REQ-DB-003 | P0 | Implemented | Database must persist folder roots, roles, protection state, priority, and exclusions. | Folder configuration survives restart. |
| REQ-DB-004 | P0 | Implemented | Database must persist canonical path and display path. | Supports normalized matching and UI display. |
| REQ-DB-005 | P0 | Implemented | Database must persist size, mtime, ctime where available, device id, and inode/file id where available. | Supports identity and cache validation. |
| REQ-DB-006 | P1 | Implemented | Database must persist symlink/junction metadata. | Link traversal decisions are auditable. |
| REQ-DB-007 | P0 | Implemented | Database must persist partial hash and full hash. | Exact duplicate indexing is resumable. |
| REQ-DB-008 | P1 | Implemented | Database must persist image metadata: dimensions, EXIF datetime, camera model, and orientation where available. | UI/rules can use image metadata. |
| REQ-DB-009 | P1 | Implemented | Database must persist video metadata: duration, resolution, codec, and bitrate where available. | UI/rules can use video metadata. |
| REQ-DB-010 | P1 | Implemented | Database must persist perceptual hashes, frame hashes, similarity scores, and cluster ids. | Similar-media scans are resumable. |
| REQ-DB-011 | P0 | Implemented | Database must persist duplicate groups, scan sessions, actions, failures, and skipped files. | History and resumability work. |
| REQ-DB-012 | P1 | Implemented | `ctime` must be treated as platform-equivalent creation/metadata-change time and not as sole identity/cache signal. | Handles Windows vs Unix semantics. |
| REQ-DB-013 | P0 | Implemented | Cached hashes must be reused when identity, size, and mtime match. | Re-scan avoids unnecessary hashing. |
| REQ-DB-014 | P1 | Implemented | Cache validation must tolerate small mtime skew when size and stronger identity signals match. | Backup-tool mtime jitter does not force needless rehashing. |
| REQ-DB-015 | P0 | Implemented | Externally moved/deleted files must be marked missing instead of causing fatal errors. | Scans continue. |
| REQ-DB-016 | P0 | Implemented | Changed files must invalidate stale hashes and be rescanned. | Cache remains correct. |
| REQ-DB-017 | P0 | Implemented | Folder structure changes must be handled incrementally. | Added/removed files update knowledge. |
| REQ-DB-018 | P0 | Implemented | Interrupted scans must continue from unprocessed files. | Restart resumes work. |
| REQ-DB-019 | P0 | Implemented | Database must include schema versioning. | Migrations know current schema. |
| REQ-DB-020 | P0 | Implemented | Database migrations must run automatically. | App upgrades schema on startup. |
| REQ-DB-021 | P0 | Implemented | If migration fails, existing DB must be backed up, readable folder config preserved, and indexes rebuilt from scratch. | Failure has recovery path. |
| REQ-DB-022 | P0 | Implemented | App must detect SQLite corruption on startup. | Corruption is not ignored. |
| REQ-DB-023 | P0 | Implemented | If corruption is detected, user must be prompted to rebuild after backing up damaged DB. | User has safe recovery. |
| REQ-DB-024 | P1 | Implemented | Entries for folders removed from GUI must be pruned. | Database does not accumulate stale removed-folder data forever. |
| REQ-DB-025 | P1 | Implemented | Missing files must be marked first, then pruned after configurable retention window. | Temporary disconnections are tolerated. |
| REQ-DB-026 | P0 | Implemented | Long scan/index writes must use batch transactions. | SQLite overhead remains controlled. |
| REQ-DB-027 | P0 | Implemented | Backup/delete/trash operation logs must be written in a transaction per batch. | Action history is consistent. |
| REQ-DB-028 | P0 | Implemented | Action execution must record enough progress to recover after crash and show partial completion accurately. | History can explain interrupted action batches. |

## 11. Architecture And Dependencies

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-ARCH-001 | P0 | Implemented | Project must be converted into a package-style structure under `DuplicateManager/`. | Source is no longer one monolithic script. |
| REQ-ARCH-002 | P1 | Implemented | Package must include GUI entrypoint, core scanner, indexer, exact duplicate engine, similar media engine, actions, persistence, filesystem utilities, models, and UI modules. | Modules exist with clear responsibilities. |
| REQ-ARCH-003 | P0 | Implemented | Project must include `tests/`, `pyproject.toml`, `README.md`, and platform launchers. | Project is installable/testable. |
| REQ-ARCH-004 | P0 | Implemented | GUI framework must be PySide6/Qt. | Desktop app launches with Qt. |
| REQ-ARCH-005 | P0 | Implemented | Required dependencies must include `send2trash`, `pillow`, `imagehash`, `opencv-python`, `numpy`, `platformdirs`, and optional `rich` for CLI/dev diagnostics. | Dependencies are declared in metadata. |
| REQ-ARCH-006 | P1 | Implemented | Video support may use OpenCV and FFmpeg/ffprobe if available on PATH or user-configured. | App can detect video support capabilities. |
| REQ-ARCH-007 | P1 | Implemented | If FFmpeg/OpenCV video support is unavailable, app must degrade gracefully per video fallback requirements. | No hard crash from missing video tooling. |
| REQ-ARCH-008 | P0 | Implemented | Exact duplicate indexing must use file size, physical identity, filename optimization, partial hash, and full hash. | Engine uses staged strategy. |
| REQ-ARCH-009 | P0 | Implemented | Exact duplicate groups must be modeled as full hash -> physical files -> paths. | Hard-link safety is representable. |
| REQ-ARCH-010 | P0 | Implemented | Index operations must stream from SQLite and avoid loading entire library into RAM. | Supports large libraries. |

## 12. GUI Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-GUI-001 | P1 | Implemented | Main UI must include Dashboard tab. | Dashboard exists. |
| REQ-GUI-002 | P1 | Implemented | Dashboard must show quick-start scan, scan status, indexed folders, media totals, duplicate space estimate, similar-candidate count, last scan time, and resume/continue. | Dashboard supports entry-level workflow and status. |
| REQ-GUI-003 | P1 | Implemented | Main UI must include Folders tab. | Folder management exists. |
| REQ-GUI-004 | P1 | Implemented | Folders tab must support add/remove by picker or drag/drop. | User can configure folders easily. |
| REQ-GUI-005 | P1 | Implemented | Folders tab must assign role: Source, Destination, Normal, Excluded, or custom group. | Role state persists. |
| REQ-GUI-006 | P1 | Implemented | Folders tab must set folder priority and "never delete automatically" protection. | Keeper rules are user-configurable. |
| REQ-GUI-007 | P1 | Implemented | Folders tab must choose backup root and warn for overlaps, missing folders, symlinks/junctions, network shares, and backup conflicts. | User sees risky configuration. |
| REQ-GUI-008 | P1 | Implemented | Main UI must include Exact Duplicates tab. | Exact results have dedicated review surface. |
| REQ-GUI-009 | P1 | Implemented | Exact Duplicates tab must show grouped table, filters, all files in group, previews, paths, keeper selector, protected indicators, metadata columns, and actions. | User can review and act on exact groups. |
| REQ-GUI-010 | P1 | Implemented | Exact Duplicates filters must include source/source, source/destination, destination/destination, normal scan, and all. | User can isolate group types. |
| REQ-GUI-011 | P1 | Implemented | Exact Duplicates tab must provide right-click open file and reveal containing folder. | User can verify files in OS. |
| REQ-GUI-012 | P1 | Implemented | Main UI must include Similar Photos/Videos tab. | Similar review has dedicated surface. |
| REQ-GUI-013 | P1 | Implemented | Similar tab must show cluster browser, score sorting/filtering, threshold slider, previews, side-by-side comparison, metadata, selections, and "mark as not similar". | Similar workflow is reviewable. |
| REQ-GUI-014 | P1 | Implemented | Similar tab must provide right-click open file and reveal containing folder. | User can verify candidates in OS. |
| REQ-GUI-015 | P1 | Implemented | Main UI must include History tab. | User can inspect prior scans/actions/errors. |
| REQ-GUI-016 | P1 | Implemented | History tab must show scan sessions, action logs, backup locations, trash/permanent delete status, errors/skipped files, and undo backup move where possible. | History is actionable. |
| REQ-GUI-017 | P1 | Implemented | Main UI must include Settings tab. | Settings surface exists. |
| REQ-GUI-018 | P1 | Implemented | Settings must include database location, hash chunk size, worker count, throttling, exclusions, extensions, default action mode, keeper rules, and FFmpeg path. | Configuration is user-editable. |
| REQ-GUI-019 | P2 | Implemented | UI must persist view preferences: column visibility, sort order, and window layout. | Review workflow survives restart. |
| REQ-GUI-020 | P1 | Implemented | GUI must show current phase, processed/remaining count, ETA, current folder/file, and pause/resume/cancel controls for long tasks. | User can monitor and control work. |
| REQ-GUI-021 | P0 | Implemented | Filesystem, hashing, metadata, thumbnail, and similarity work must run off the GUI thread. | UI remains responsive. |
| REQ-GUI-022 | P0 | Implemented | Worker communication must use Qt queued signals or a thread-safe task/result queue. | Background work updates UI safely. |
| REQ-GUI-023 | P0 | Implemented | Cancel must persist progress and leave database consistent. | Cancel is safe. |

## 13. Performance And Resource Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-PERF-001 | P1 | Implemented | App must handle at least 300,000 files without running out of memory on a typical consumer machine. | Large-library test passes. |
| REQ-PERF-002 | P0 | Implemented | Indexing and grouping must stream from SQLite where practical instead of materializing all hashes/paths in memory. | Memory remains bounded. |
| REQ-PERF-003 | P1 | Implemented | Worker count must be user-configurable. | Settings control concurrency. |
| REQ-PERF-004 | P1 | Implemented | CPU/disk throttling must cap concurrent workers. | User can reduce system impact. |
| REQ-PERF-005 | P2 | Implemented | CPU/disk throttling may add small sleeps between batches. | Throttle mode reduces pressure. |
| REQ-PERF-006 | P1 | Implemented | Long scans must support pause and resume. | User can pause expensive work. |
| REQ-PERF-007 | P1 | Implemented | UI must explain that similar-media scans are heavier than exact duplicate scans and allow smaller folder sets. | User has realistic expectations. |
| REQ-PERF-008 | P1 | Implemented | Network shares and removable drives must be resumable and tolerant of disconnects. | Disconnects are logged and recoverable. |

## 14. Actions And Reports

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-ACT-001 | P0 | Implemented | Backup action must move selected files to backup root. | Files are moved, not copied, unless future story changes behavior. |
| REQ-ACT-002 | P0 | Implemented | Backup action must record original path and backup path. | Undo/report can locate files. |
| REQ-ACT-003 | P0 | Implemented | Trash action must use `send2trash`. | OS trash is used when possible. |
| REQ-ACT-004 | P0 | Implemented | Trash failures must be logged and fallback prompts shown. | Failure is visible and safe. |
| REQ-ACT-005 | P0 | Implemented | Permanent delete action must require explicit extra confirmation. | Irreversible action is guarded. |
| REQ-ACT-006 | P0 | Implemented | Permanent delete action must be recorded in action history. | Audit trail exists. |
| REQ-RPT-001 | P1 | Implemented | Reports must export CSV. | CSV export includes required fields. |
| REQ-RPT-002 | P1 | Implemented | Reports must export JSON. | JSON export includes required fields. |
| REQ-RPT-003 | P1 | Implemented | Reports must include group id, keeper, candidates, paths, hashes, similarity score where applicable, action status, and error status. | Report is useful for audit/review. |

## 15. Competitive Feature Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-COMP-001 | P1 | Implemented | DuplicateManager must match the safety value of dupeGuru reference folders through protected folders and "never delete automatically". | Protected folders prevent automatic removal. |
| REQ-COMP-002 | P1 | Implemented | DuplicateManager must provide exact/similar modes, matching sliders, rotated/flipped handling, selection rules, protected folders, image/detail views, metadata panels, and trash/move choices comparable to commercial photo duplicate tools. | Core UX parity is covered by mode/UI requirements. |
| REQ-COMP-003 | P1 | Implemented | DuplicateManager must keep a simple pick-folder, scan, review, delete/move workflow. | Dashboard quick scan satisfies this. |
| REQ-COMP-004 | P3 | Proposed | Cloud integrations are future features, not v1 requirements. | Dropbox/Google Drive/Lightroom/Photos libraries are deferred. |
| REQ-COMP-005 | P3 | Proposed | Music duplicate mode based on tags is a future feature, not v1 requirement. | Out of v1 scope. |
| REQ-COMP-006 | P3 | Proposed | Multilingual UI is a future feature, not v1 requirement. | Out of v1 scope. |

## 16. Test Requirements

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-TEST-001 | P0 | Implemented | Unit tests must cover exact duplicate grouping across source/source, source/destination, and destination/destination. | All group types tested. |
| REQ-TEST-002 | P0 | Implemented | Unit tests must verify same-name optimization does not miss renamed duplicates. | Filename never replaces hash correctness. |
| REQ-TEST-003 | P0 | Implemented | Unit tests must verify hard links are one physical copy on same volume and independent across volumes. | Hard-link safety covered. |
| REQ-TEST-004 | P0 | Implemented | Unit tests must cover keeper rules and protected-folder blocking. | Safety rules tested. |
| REQ-TEST-005 | P1 | Implemented | Unit tests must cover backup path generation. | Backup structure verified. |
| REQ-TEST-006 | P0 | Implemented | Unit tests must cover cache invalidation for size/mtime changes and small mtime skew. | Cache remains correct. |
| REQ-TEST-007 | P0 | Implemented | Unit tests must cover missing/deleted files, folder overlap, backup-root exclusion, path normalization, and case handling. | Filesystem edge cases tested. |
| REQ-TEST-008 | P0 | Implemented | Integration tests must verify interrupted scan resume without rehashing unchanged files. | Resumability tested. |
| REQ-TEST-009 | P1 | Implemented | Integration tests must verify normal folder scan detects duplicates within one folder tree. | Quick scan correctness tested. |
| REQ-TEST-010 | P0 | Implemented | Integration tests must verify curated cleanup detects all supported cross-group duplicate types. | Curated mode correctness tested. |
| REQ-TEST-011 | P1 | Implemented | Integration tests must verify destination -> destination review offers both paths and blocks zero-keeper actions. | Destination cleanup safety tested. |
| REQ-TEST-012 | P0 | Implemented | Integration tests must verify backup, trash, backup failure, changed files, removed-folder pruning, and corrupted DB recovery. | Action and DB lifecycle tested. |
| REQ-TEST-013 | P0 | Implemented | Filesystem tests must cover symlink/junction loops, network disconnects, read-only files, long paths, and permission-denied folders. | Robustness tested. |
| REQ-TEST-014 | P1 | Implemented | Similar-media tests must cover rotated/flipped, cropped, and color/contrast edited photos where algorithm supports it. | Similar-photo behavior tested. |
| REQ-TEST-015 | P1 | Implemented | Similar-media tests must verify scores persist and are visible, sortable, and filterable. | Similar score UI/data tested. |
| REQ-TEST-016 | P2 | Implemented | Similar-video tests must identify near-duplicate clips in a small fixture when video support is available. | Video similarity tested conditionally. |
| REQ-TEST-017 | P1 | Implemented | GUI smoke tests must cover launch, quick scan, folder management, progress, exact groups, and similar review previews/scores. | UI basics tested. |
| REQ-TEST-018 | P0 | Implemented | Manual acceptance tests must run on a small copied photo/video fixture before the real archive. | Real archive is not first test target. |
| REQ-TEST-019 | P0 | Implemented | Manual acceptance must verify no zero-keeper groups, protected folders not auto-selected, backup root excluded, and external deletion logged. | Safety acceptance tested. |

## 17. Assumptions And Defaults

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-ASM-001 | P0 | Implemented | Target platforms are Windows, macOS, and Linux. | Cross-platform requirement applies globally. |
| REQ-ASM-002 | P0 | Implemented | Initial real archive is `F:\Photos`, but implementation must not hardcode Windows paths. | App works outside this machine. |
| REQ-ASM-003 | P0 | Implemented | GUI stack is PySide6 desktop app. | Architecture follows Qt desktop direction. |
| REQ-ASM-004 | P1 | Implemented | Exact duplicate cleanup defaults to rules plus review. | No fully automatic removal by default. |
| REQ-ASM-005 | P1 | Implemented | Similar-photo/video mode defaults to aggressive discovery with manual deletion/backup only. | Similar cleanup remains review-driven. |
| REQ-ASM-006 | P0 | Implemented | SQLite cache is the source of resumability. | Resume behavior is DB-backed. |
| REQ-ASM-007 | P0 | Implemented | Default delete action is OS trash/recycle bin where possible. | Permanent delete is not default. |
| REQ-ASM-008 | P0 | Implemented | Permanent delete is available but intentionally high-friction. | UX prevents easy irreversible action. |
| REQ-ASM-009 | P0 | Implemented | First implementation must prioritize correctness, resumability, cross-platform filesystem safety, and safe backup/delete over visual polish. | Agile ordering should reflect this. |

## 18. Requirement Coverage Workflow

| ID | Priority | Status | Requirement | Acceptance / Notes |
|---|---:|---|---|---|
| REQ-COV-001 | P0 | Implemented | Before implementation, create a requirements-to-user-stories coverage matrix. | Every non-deferred requirement maps to at least one story. |
| REQ-COV-002 | P0 | Implemented | User story completion must update requirement coverage status. | Completed stories mark covered requirements. |
| REQ-COV-003 | P0 | Implemented | Deferred requirements must be explicitly marked as deferred in Agile tracking. | Future scope remains visible. |
| REQ-COV-004 | P0 | Implemented | If a requirement changes, all linked user stories must be reviewed and updated or flagged. | Traceability survives change. |
