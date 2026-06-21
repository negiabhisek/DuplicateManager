# Decision Log

Records requirement, architecture, and Agile planning decisions that affect implementation.

| Date | Decision ID | Status | Decision | Rationale | Affected Requirements / Stories |
|---|---|---|---|---|---|
| 2026-05-21 | DEC-001 | Accepted | Build in `F:\Photos\DuplicateManager`; keep requirements under `Requirements`; keep Agile artifacts under `Requirements\Agile`. | Keeps project artifacts organized and portable across AI sessions. | REQ-PROJ-001, REQ-PROJ-002, REQ-PROJ-003 |
| 2026-05-21 | DEC-002 | Accepted | Use story-by-story implementation with handoff prompts after every story. | Allows same or different AI agents to continue safely. | REQ-AGILE-001..REQ-AGILE-007 |
| 2026-05-21 | DEC-003 | Accepted | Sprint 1 focuses on engine foundations before GUI: scaffold, config, SQLite, filesystem identity, scanner, indexer, exact grouping, CLI/dev runner. | Proves correctness and resumability before investing in UI. | US-001..US-008 |
| 2026-05-21 | DEC-004 | Accepted | Use a root-level Python package directory `duplicatemanager/` with placeholder `core/` and `ui/` packages. | Keeps imports simple for early stories while preserving the planned modular architecture. | US-001, REQ-ARCH-001, REQ-ARCH-003 |
| 2026-06-21 | DEC-005 | Accepted | Database startup will run an integrity check, auto-apply ordered migrations, and recover from corruption or migration failure by backing up the old DB, rebuilding a fresh schema, and restoring readable folder configuration rows when possible. | Satisfies US-003 safety/resilience requirements while keeping the first persistence layer small and testable. | US-003, REQ-DB-019..REQ-DB-023, REQ-ARCH-002 |

## Change Notes

- Add a new row whenever a requirement changes, a plan deviates, or a technical decision affects future stories.
- If a decision invalidates completed work, create a new change story instead of silently editing past completion notes.
