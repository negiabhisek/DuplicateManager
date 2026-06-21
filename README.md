# DuplicateManager

DuplicateManager is being converted from a one-off script into a cross-platform
desktop application for exact duplicate cleanup and similar photo/video review.

Development root:

```text
F:\Photos\DuplicateManager
```

Requirements and Agile planning live in:

```text
F:\Photos\DuplicateManager\Requirements
```

## Current State

All 5 sprints (US-001 through US-024) are complete. The application includes:

**Core Features:**
- Exact duplicate detection via staged content hashing (size → partial hash → full hash)
- Similar photo/video discovery via perceptual hashing and visual comparison
- Resumable scanning with SQLite persistence — interrupted scans continue from where they left off
- Hard-link safety — multiple paths to the same physical file are not treated as independent duplicates

**GUI (PySide6):**
- Dashboard with quick-scan workflow and scan statistics
- Folders tab with role assignment (Source/Destination/Normal/Excluded), priority, and protection
- Exact Duplicates review tab with filtering, keeper selection, and group actions
- Similar Media review tab with threshold slider, side-by-side preview, and similarity scores
- History tab with scan sessions, action logs, skipped files, and undo backup support
- Settings tab with worker count, throttle, extension filters, and database management
- Help & Guide tab with comprehensive user documentation
- Contextual help buttons (?) on every tab

**Safety:**
- Backup, Trash (send2trash), and Permanent Delete modes
- High-friction permanent delete confirmation (type DELETE)
- Detailed bulk action summaries showing file count, size, and group count
- Zero-keeper guard — cannot delete all copies in a group
- Protected folder blocking — files in protected folders are not auto-selected for removal
- File change detection before actions
- Full action history with undo for backup moves

**Testing:**
- 57 automated tests covering persistence, scanning, indexing, grouping, actions, reports, keeper rules, similar media, and GUI smoke tests

## Packaging & Distribution

To package DuplicateManager into a standalone executable using **PyInstaller**:

1. Activate your virtual environment and install PyInstaller:
   ```powershell
   py -m pip install pyinstaller
   ```
2. Build the executable:
   ```powershell
   pyinstaller --noconsole --name "DuplicateManager" src/duplicatemanager/app.py
   ```
3. The generated executable will be placed in the `dist/` directory.

To build standard package **wheels**:
```powershell
py -m pip install build
py -m build
```
This generates `.whl` and `.tar.gz` distribution source files under `dist/`.

