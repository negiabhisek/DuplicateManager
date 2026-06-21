# DuplicateManager Agile Backlog

This backlog is driven by `Requirement.md`. Each story must reference requirement IDs and update `CoverageMatrix.md` when completed.

## Status Legend

- `Planned`: ready to implement when dependencies are met.
- `In Progress`: currently being implemented.
- `Completed`: implemented and verified.
- `Blocked`: cannot proceed.
- `Deferred`: intentionally postponed.
- `Changed`: needs rework because requirements changed.

## Sprint 1: Foundation And Exact Duplicate Engine

Goal: create a proper project foundation and prove resumable exact-duplicate detection without GUI complexity.

| Order | Story ID | Status | Title | Requirement IDs | Depends On |
|---:|---|---|---|---|---|
| 1 | US-001 | Completed | Project scaffold and dependency metadata | REQ-PROJ-001, REQ-PROJ-004, REQ-PROJ-005, REQ-ARCH-001, REQ-ARCH-003, REQ-ARCH-005, REQ-ASM-002, REQ-ASM-009 | None |
| 2 | US-002 | Completed | Configuration and app paths foundation | REQ-PROJ-001, REQ-PROJ-002, REQ-DB-002, REQ-ASM-002 | US-001 |
| 3 | US-003 | Completed | SQLite schema versioning and migration base | REQ-DB-001, REQ-DB-019, REQ-DB-020, REQ-DB-021, REQ-DB-022, REQ-DB-023, REQ-ARCH-002 | US-001, US-002 |
| 4 | US-004 | Completed | Cross-platform path normalization and filesystem identity | REQ-FS-001..REQ-FS-006, REQ-FS-011, REQ-FS-012, REQ-DB-004, REQ-DB-005, REQ-DB-012 | US-001 |
| 5 | US-005 | Completed | Recursive scanner with exclusions, links, and non-regular file handling | REQ-MEDIA-007, REQ-MEDIA-008, REQ-FS-007..REQ-FS-010, REQ-FS-013..REQ-FS-015, REQ-DB-006, REQ-DB-015, REQ-DB-017 | US-003, US-004 |
| 6 | US-006 | Completed | Resumable exact hash indexer | REQ-MODE-002, REQ-DB-007, REQ-DB-013, REQ-DB-014, REQ-DB-016, REQ-DB-018, REQ-DB-026, REQ-ARCH-008, REQ-ARCH-010, REQ-PERF-002, REQ-TEST-002, REQ-TEST-006 | US-003, US-005 |
| 7 | US-007 | Completed | Exact duplicate grouping engine with hard-link safety | REQ-MODE-001, REQ-MODE-004..REQ-MODE-008, REQ-ARCH-009, REQ-FS-011, REQ-FS-012, REQ-TEST-001, REQ-TEST-002, REQ-TEST-003 | US-006 |
| 8 | US-008 | Completed | CLI/dev runner for exact duplicate scan fixtures | REQ-MODE-010, REQ-TEST-008, REQ-TEST-009, REQ-TEST-010, REQ-TEST-018, REQ-COV-002 | US-007 |

## Sprint 2: Safe Actions

Goal: add safe backup/trash/permanent delete behavior after exact duplicate groups are reliable.

| Order | Story ID | Status | Title | Requirement IDs | Depends On |
|---:|---|---|---|---|---|
| 9 | US-009 | Completed | Folder roles, protection flags, and keeper rules | REQ-MODE-003, REQ-KEEP-001..REQ-KEEP-010, REQ-DB-003, REQ-ASM-004, REQ-TEST-004 | US-007 |
| 10 | US-010 | Completed | Backup action with structure preservation and failure handling | REQ-MODE-012, REQ-BACKUP-001..REQ-BACKUP-006, REQ-ACT-001, REQ-ACT-002, REQ-SAFE-002, REQ-SAFE-006, REQ-SAFE-007, REQ-TEST-005, REQ-TEST-012, REQ-TEST-019 | US-009 |
| 11 | US-011 | Completed | Trash and permanent delete safety layer | REQ-MODE-012, REQ-SAFE-003..REQ-SAFE-014, REQ-ACT-003..REQ-ACT-006, REQ-ASM-007, REQ-ASM-008, REQ-TEST-012, REQ-TEST-019 | US-009 |
| 12 | US-012 | Completed | CSV/JSON reports and action history export | REQ-RPT-001..REQ-RPT-003, REQ-DB-011, REQ-DB-027, REQ-DB-028, REQ-TEST-012 | US-010, US-011 |

## Sprint 3: GUI Foundation And Exact Duplicate Review

Goal: create usable desktop UI for folder setup, progress, exact duplicate review, and safe actions.

| Order | Story ID | Status | Title | Requirement IDs | Depends On |
|---:|---|---|---|---|---|
| 13 | US-013 | Completed | PySide6 app shell and navigation tabs | REQ-ARCH-004, REQ-GUI-001, REQ-GUI-003, REQ-GUI-008, REQ-GUI-015, REQ-GUI-017, REQ-ASM-003 | US-001 |
| 14 | US-014 | Completed | Dashboard quick scan and progress model | REQ-GUI-002, REQ-GUI-020..REQ-GUI-023, REQ-MODE-011 | US-008, US-013 |
| 15 | US-015 | Completed | Folders tab with roles, protection, warnings, and backup root | REQ-GUI-004..REQ-GUI-007 | US-013, US-009 |
| 16 | US-016 | Completed | Exact Duplicates review tab | REQ-GUI-009..REQ-GUI-011, REQ-MODE-009, REQ-MODE-012, REQ-TEST-011 | US-012, US-013 |

## Sprint 4: Similar Media

Goal: add aggressive similar-photo/video candidate discovery with manual review.

| Order | Story ID | Status | Title | Requirement IDs | Depends On |
|---:|---|---|---|---|---|
| 17 | US-017 | Completed | Image metadata and thumbnail pipeline | REQ-MEDIA-002, REQ-DB-008, REQ-SIM-003 | US-005 |
| 18 | US-018 | Completed | Similar-photo engine and scores | REQ-MODE-001, REQ-SIM-001..REQ-SIM-005, REQ-SIM-009, REQ-SIM-012, REQ-SIM-013, REQ-ASM-005, REQ-TEST-014, REQ-TEST-015 | US-017 |
| 19 | US-019 | Completed | Video support detection and fallback | REQ-MEDIA-004, REQ-SIM-006..REQ-SIM-008, REQ-SIM-014, REQ-SIM-015, REQ-ARCH-006, REQ-ARCH-007, REQ-TEST-016 | US-005 |
| 20 | US-020 | Completed | Similar Photos/Videos review UI | REQ-MODE-013, REQ-GUI-012..REQ-GUI-014, REQ-SIM-010, REQ-SIM-011, REQ-TEST-015 | US-018, US-019, US-013 |

## Sprint 5: Hardening, Performance, And Packaging

| Order | Story ID | Status | Title | Requirement IDs | Depends On |
|---:|---|---|---|---|---|
| 21 | US-021 | Completed | Performance controls and large-library streaming verification | REQ-PERF-001..REQ-PERF-008 | US-008 |
| 22 | US-022 | Completed | History tab and undo polish | REQ-GUI-015, REQ-GUI-016 | US-012, US-013 |
| 23 | US-023 | Completed | Settings persistence and view preferences | REQ-GUI-018, REQ-GUI-019 | US-013 |
| 24 | US-024 | Completed | Cross-platform smoke tests and packaging docs | REQ-PROJ-003, REQ-TEST-013, REQ-TEST-017, REQ-ASM-001, REQ-ASM-006, REQ-COMP-003 | US-020 |

## Deferred / Future Scope

| Story ID | Status | Title | Requirement IDs |
|---|---|---|---|
| FUT-001 | Deferred | Cloud integrations | REQ-COMP-004 |
| FUT-002 | Deferred | Music duplicate mode | REQ-COMP-005 |
| FUT-003 | Deferred | Multilingual UI | REQ-COMP-006 |
