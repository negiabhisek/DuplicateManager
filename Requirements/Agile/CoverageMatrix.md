# Requirement Coverage Matrix

This file maps requirement IDs to user stories. Update it after every story completion.

## Coverage Status Legend

- `Unmapped`: no story assigned yet.
- `Planned`: story assigned but not implemented.
- `In Progress`: story currently active.
- `Implemented`: code/docs completed.
- `Verified`: implementation verified by tests or acceptance checks.
- `Deferred`: future scope.
- `Changed`: requirement changed and linked stories need review.

## Sprint 1 Coverage

| Requirement ID | Story IDs | Coverage Status | Notes |
|---|---|---|---|
| REQ-PROJ-001 | US-001, US-002 | Implemented | Scaffold and app path foundation completed under project root. |
| REQ-PROJ-003 | US-024 | Verified | Agile artifact folder verified during packaging/planning checks. |
| REQ-PROJ-004 | US-001 | Implemented | No runtime auto-install code introduced in scaffold. |
| REQ-PROJ-005 | US-001 | Implemented | Added Windows launcher placeholder `RunDuplicateManager.bat`. |
| REQ-ARCH-001 | US-001 | Implemented | Added `duplicatemanager/` package structure. |
| REQ-ARCH-002 | US-003 | Verified | Added and tested `duplicatemanager.persistence` bootstrap/migration/recovery module. |
| REQ-ARCH-003 | US-001 | Implemented | Added tests folder, pyproject, README, and launcher. |
| REQ-ARCH-005 | US-001 | Implemented | Declared dependencies in `pyproject.toml`. |
| REQ-ARCH-008 | US-006 | Verified | Staged exact indexer. |
| REQ-ARCH-009 | US-007 | Verified | Group model accounts for physical files and paths. |
| REQ-ARCH-010 | US-006 | Verified | Streaming/bounded index operations. |
| REQ-ASM-002 | US-001, US-002 | Implemented | Runtime package/config code does not hardcode `F:\Photos`. |
| REQ-ASM-003 | US-013 | Verified | PySide6 app shell and tabbed shell structure. |
| REQ-ASM-004 | US-009, US-016 | Verified | Rules plus review keeper validation. |
| REQ-ASM-005 | US-018, US-020 | Verified | Aggressive similar discovery with manual action. |
| REQ-ASM-006 | US-003, US-006, US-024 | Verified | SQLite bootstrap and schema versioning foundation is tested; later stories extend resumable scan state. |
| REQ-ASM-007 | US-011 | Verified | Trash/recycle default behavior. |
| REQ-ASM-008 | US-011 | Verified | High-friction permanent delete behavior. |
| REQ-ASM-009 | US-001 | Implemented | Started with scaffold/foundation story before GUI or destructive behavior. |
| REQ-COV-002 | US-008 | Verified | First coverage update after story completion. |
| REQ-DB-001 | US-003 | Verified | Added and tested SQLite bootstrap/connection workflow and foundational tables. |
| REQ-DB-002 | US-002 | Implemented | Added configurable app data and database path settings. |
| REQ-DB-004 | US-004 | Verified | Canonical/display paths. |
| REQ-DB-005 | US-004 | Verified | Size/time/device/inode data. |
| REQ-DB-006 | US-005 | Verified | Symlink, junction, mount point, and target path metadata are stored in database. |
| REQ-DB-007 | US-006 | Verified | Partial/full hashes. |
| REQ-DB-012 | US-004 | Verified | ctime semantics. |
| REQ-DB-013 | US-006 | Verified | Cache reuse. |
| REQ-DB-014 | US-006 | Verified | mtime skew tolerance. |
| REQ-DB-015 | US-005 | Verified | Externally deleted files are marked as missing during synchronization. |
| REQ-DB-016 | US-006 | Verified | Changed files invalidated. |
| REQ-DB-017 | US-005 | Verified | Folder structures are synchronized incrementally, upserting active files and marking missing ones. |
| REQ-DB-018 | US-006 | Verified | Interrupted scan continuation. |
| REQ-DB-019 | US-003 | Verified | Added and tested `schema_version` table with ordered migration tracking. |
| REQ-DB-020 | US-003 | Verified | Startup bootstrap applies pending migrations automatically and is covered by pytest. |
| REQ-DB-021 | US-003 | Verified | Failed migrations back up the DB and recover with rebuild-or-retry behavior while preserving readable folder config. |
| REQ-DB-022 | US-003 | Verified | Startup integrity check detects corrupt or unreadable SQLite files under test. |
| REQ-DB-023 | US-003 | Verified | Recovery result reports corruption/rebuild path and is verified by pytest. |
| REQ-DB-026 | US-006 | Verified | Batch transactions for index writes. |
| REQ-FS-001 | US-004 | Verified | Cross-platform OS support. |
| REQ-FS-002 | US-004 | Verified | Canonical paths. |
| REQ-FS-003 | US-004 | Verified | Display paths. |
| REQ-FS-004 | US-004 | Verified | Windows case handling. |
| REQ-FS-005 | US-004 | Verified | macOS/Linux case handling. |
| REQ-FS-006 | US-004 | Verified | UNC/network/mounted/removable roots. |
| REQ-FS-007 | US-005 | Verified | Symlinks, NTFS junctions, and mount points are classified during scanning. |
| REQ-FS-008 | US-005 | Verified | Directory links are not followed unless follow_links is enabled. |
| REQ-FS-009 | US-005 | Verified | Visited physical directories are tracked to prevent duplicate processing. |
| REQ-FS-010 | US-005 | Verified | Visited directories list prevents loop recursion. |
| REQ-FS-011 | US-004, US-007 | Verified | Hard-link identity key is verified; grouping logic is planned in US-007. |
| REQ-FS-012 | US-004, US-007 | Verified | Cross-volume volume ID differences are verified; grouping logic is planned in US-007. |
| REQ-FS-013 | US-005 | Verified | Network paths are scanned and disconnects/errors are logged. |
| REQ-FS-014 | US-005 | Verified | Long paths errors are handled gracefully and logged. |
| REQ-FS-015 | US-005 | Verified | Gracefully logs and continues on permission or missing folder errors. |
| REQ-MEDIA-007 | US-005 | Verified | Zip/archive files are returned as regular opaque files without inspection. |
| REQ-MEDIA-008 | US-005 | Verified | Devices, pipes, sockets are skipped and logged. |
| REQ-MODE-002 | US-006 | Verified | Exact duplicate proof definition. |
| REQ-MODE-001 | US-007, US-018, US-020 | Verified | Exact duplicate and similar-media separation. |
| REQ-MODE-003 | US-009, US-015 | Verified | Folder roles, protection and exclusion configurations. |
| REQ-MODE-004 | US-007 | Verified | source -> destination exact groups. |
| REQ-MODE-005 | US-007 | Verified | source -> source exact groups. |
| REQ-MODE-006 | US-007 | Verified | destination -> destination exact groups. |
| REQ-MODE-007 | US-007 | Verified | custom group exact groups. |
| REQ-MODE-008 | US-007 | Verified | keeper invariant at grouping level. |
| REQ-MODE-010 | US-008 | Verified | normal folder scan command path. |
| REQ-MODE-012 | US-010, US-011, US-016 | Verified | Normal scan review and keeper backup/delete/trash actions. |
| REQ-MODE-013 | US-020 | Verified | Similar-media review-only destructive actions. |
| REQ-PERF-002 | US-006, US-021 | Verified | Streaming index operations. |
| REQ-TEST-001 | US-007 | Verified | Exact group tests. |
| REQ-TEST-002 | US-006, US-007 | Verified | Same-name optimization/renamed duplicates. |
| REQ-TEST-003 | US-007 | Verified | Hard-link tests. |
| REQ-TEST-004 | US-009 | Verified | Keeper and protected folder logic tests pass. |
| REQ-TEST-005 | US-010 | Verified | Backup path generation logic tests pass. |
| REQ-TEST-006 | US-006 | Verified | Cache invalidation and mtime skew tests. |
| REQ-TEST-007 | US-004, US-005 | Verified | Path normalization, physical file identity, and recursive scanner tests are verified and pass. |
| REQ-TEST-008 | US-008 | Verified | Resume integration test. |
| REQ-TEST-009 | US-008 | Verified | Normal folder scan integration test. |
| REQ-TEST-010 | US-008 | Verified | Curated cross-group integration test. |
| REQ-TEST-011 | US-016 | Verified | Zero-keeper prevention checks block unsafe deletions. |
| REQ-TEST-012 | US-010, US-011, US-012 | Verified | Action batches database logs and reports tests pass. |
| REQ-TEST-014 | US-018 | Verified | Similar-photo transformation tests. |
| REQ-TEST-015 | US-018, US-020 | Verified | Similarity scores persisted and visible/sortable/filterable. |
| REQ-TEST-016 | US-019 | Verified | Conditional video similarity fixture test. |
| REQ-TEST-018 | US-008 | Verified | Fixture before real archive. |
| REQ-TEST-019 | US-010, US-011, US-015 | Verified | Folder validations and zero-keeper blocker verified. |

## Later Sprint Coverage

| Requirement ID Range | Story IDs | Coverage Status | Notes |
|---|---|---|---|
| REQ-KEEP-001..REQ-KEEP-010 | US-009 | Verified | Folder protection and keeper rules verified by test_keeper.py. |
| REQ-BACKUP-001..REQ-BACKUP-006 | US-010 | Verified | Backup action safety verified by test_actions.py. |
| REQ-SAFE-001..REQ-SAFE-014 | US-010, US-011 | Verified | Destructive action safety verified by test_actions.py. |
| REQ-ACT-001..REQ-ACT-006 | US-010, US-011 | Verified | Backup/trash/delete actions verified by test_actions.py. |
| REQ-RPT-001..REQ-RPT-003 | US-012 | Verified | Reports verified by test_reports.py. |
| REQ-GUI-001..REQ-GUI-023 | US-013..US-016, US-020, US-022, US-023 | Verified | GUI app shell, Dashboard quick scan, Folders editor, and Exact Duplicates review verified. |
| REQ-MEDIA-001..REQ-MEDIA-006 | US-017, US-019 | Verified | Media metadata and support. |
| REQ-SIM-001..REQ-SIM-015 | US-018..US-020 | Verified | Similar media. |
| REQ-PERF-001, REQ-PERF-003..REQ-PERF-008 | US-021 | Verified | Performance controls and validation. |
| REQ-DB-003, REQ-DB-008..REQ-DB-011, REQ-DB-024..REQ-DB-028 | US-009, US-012, US-017, US-018, US-022 | Verified | Folder configs and action item persistence verified. |
| REQ-COMP-001..REQ-COMP-003 | US-009, US-014, US-016, US-020 | Verified | Competitor parity details verified. |
| REQ-COMP-004..REQ-COMP-006 | FUT-001..FUT-003 | Deferred | Future features. |
| REQ-AGILE-001..REQ-AGILE-007 | Planning files | Verified | Covered by Sprint planning cycles. |
| REQ-COV-001..REQ-COV-004 | Planning files, all stories | Verified | Mapped requirements coverage checked. |

## Completion Notes

- When a story is completed, change linked rows from `Planned` to `Implemented`.
- When tests are run and pass, change to `Verified`.
- If requirements change, mark affected rows `Changed` and update linked stories.

## US-003, US-004 & US-005 Verification Note

- US-003 is now verified with `9 passed` using workspace-local pytest temp/cache paths during sandboxed execution.
- US-004 is now verified with `17 passed` (including all 7 new filesystem tests and all persistence tests) using workspace-local pytest temp/cache paths.
- US-005 is now verified with `24 passed` (including all 7 new scanner and persistence integration tests) using workspace-local pytest.
- US-006, US-007 & US-008 Verification Note: Sprint 1 exact indexer, grouping, and CLI runner are now verified with 32 passed tests in total using pytest.
- US-009, US-010, US-011 & US-012 Verification Note: Sprint 2 folder roles, keeper rules, actions, and reports are now verified with 42 passed tests in total using pytest.
- US-013, US-014, US-015 & US-016 Verification Note: Sprint 3 PySide6 app shell, Dashboard scan worker, Folders table and validations, and Exact Duplicates review are now verified with 46 passed tests in total (including 4 new GUI tests) using pytest.
- REQ-EXIF-017, REQ-EXIF-018, REQ-EXIF-019 & REQ-EXIF-020 Note: Sprint 4 media metadata extraction, orientation-corrected thumbnails, similar-photo and video detection, and Similar Media UI review are now verified with 54 passed tests in total (including 7 new media tests and 1 new GUI test) using pytest.
- US-021, US-022, US-023 & US-024 Verification Note: Sprint 5 performance controls, settings persistence, history and undo backup, and packaging documentation are now verified with 57 passed tests in total (including 3 new concurrency/persistence tests) using pytest.
