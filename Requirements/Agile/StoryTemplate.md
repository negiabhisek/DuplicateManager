# User Story Template

Copy this template for each story under `Requirements/Agile/Stories`.

## Story ID
US-000

## Title
Short implementation title.

## Status
Planned

## Requirement IDs
- REQ-...

## User Story
As a `<user/persona>`, I want `<capability>` so that `<value>`.

## Scope
- What this story must implement.

## Non-Scope
- What this story must not implement.

## Required Context
- Relevant files.
- Relevant requirement notes.
- Important decisions from `DecisionLog.md`.

## Implementation Notes
- Concrete implementation guidance.
- Expected modules/files.
- Constraints and safety rules.

## Acceptance Criteria
- [ ] Observable criterion.

## Test Expectations
- Tests/checks to run.

## Dependencies / Blockers
- Prior stories or decisions needed first.

## Completion Notes
- Filled when done.

## Changed Files
- Filled when done.

## Requirement Coverage Updates
- Filled when done.

## Handoff Prompt
Paste this into the next chat after completing this story:

```text
Continue DuplicateManager development. Read:
F:\Photos\DuplicateManager\Requirements\Requirement.md
F:\Photos\DuplicateManager\Requirements\Agile\Backlog.md
F:\Photos\DuplicateManager\Requirements\Agile\CoverageMatrix.md
F:\Photos\DuplicateManager\Requirements\Agile\Stories\US-000.md

Implement only US-000. Update the story status, completion notes, changed files, tests run, coverage matrix, and next handoff prompt when done.
```
