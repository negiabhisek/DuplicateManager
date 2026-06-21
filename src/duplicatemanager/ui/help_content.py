"""Central repository of all user-facing help text for DuplicateManager.

Written in simple language for non-technical users.
All text is HTML-formatted for display in Qt QLabel widgets.
"""

# ──────────────────────────────────────────────────────────────────────
# Tab-specific contextual help
# ──────────────────────────────────────────────────────────────────────

HELP_DASHBOARD = """
<h3>📊 Dashboard — Your Starting Point</h3>

<p>The Dashboard shows you a quick summary of your files and gives you
the easiest way to start finding duplicates.</p>

<h4>What you see here:</h4>
<ul>
  <li><b>Configured Folders</b> — How many folders you've added for scanning.</li>
  <li><b>Total Files Indexed</b> — How many files have been scanned so far.</li>
  <li><b>Exact Duplicate Groups</b> — How many groups of identical files were found.</li>
  <li><b>Space Saved Estimate</b> — How much disk space you've freed up by cleaning duplicates.</li>
  <li><b>Last Scan Session</b> — When the last scan was run and whether it finished.</li>
</ul>

<h4>How to start scanning:</h4>
<ol>
  <li><b>Scan Configured Folders</b> — Scans all the folders you've set up in the
      Folders tab. Use this when you've already configured your folders.</li>
  <li><b>Scan a Folder Now...</b> — The quickest way to get started. Just pick any
      folder on your computer and the app will scan it immediately for duplicates.</li>
</ol>

<h4>During a scan:</h4>
<ul>
  <li><b>Pause</b> / <b>Resume</b> — Temporarily pause the scan if your computer
      is running slowly. You can resume anytime.</li>
  <li><b>Cancel</b> — Stop the scan. Don't worry — all progress is saved.
      Next time you scan, it picks up where it left off.</li>
</ul>
"""

HELP_FOLDERS = """
<h3>📁 Folders — Choose What to Scan</h3>

<p>This is where you tell the app which folders to look through for duplicates.</p>

<h4>Adding folders:</h4>
<p>Click <b>"Add Folder..."</b> and pick any folder from your computer.
You can add as many folders as you like.</p>

<h4>Understanding folder settings:</h4>
<ul>
  <li><b>Role</b> — Tells the app how to treat this folder:
    <ul>
      <li><b>Normal</b> — Just scan it for duplicates. Good for most cases.</li>
      <li><b>Source</b> — Your "master" or "original" copies. The app will
          prefer to keep files from Source folders.</li>
      <li><b>Destination</b> — A folder where copies may have ended up (like a
          backup drive or an export folder).</li>
    </ul>
  </li>
  <li><b>Priority</b> — A number from 0 to 100. Higher numbers mean the app
      prefers to keep files from this folder. Useful when you have multiple
      important folders.</li>
  <li><b>Never Delete</b> ✅ — When checked, the app will <b>never automatically
      pick files from this folder for removal</b>. Think of it as a safety lock.
      You can still manually choose to remove files from here, but the app won't
      suggest it.</li>
  <li><b>Excluded</b> ✅ — When checked, this folder is completely skipped
      during scans. Useful for system folders or folders you know don't have
      duplicates.</li>
</ul>

<h4>Backup Root Directory:</h4>
<p>When you choose to "backup" duplicate files instead of deleting them,
they get moved here. The app preserves the original folder structure inside
the backup folder so you can find them later if needed.</p>

<h4>Warnings:</h4>
<p>The app will warn you about potential problems like overlapping folders,
missing directories, or network drives that might be slow.</p>
"""

HELP_EXACT_DUPLICATES = """
<h3>🔍 Exact Duplicates — Find Identical Files</h3>

<p>This tab shows groups of files that are <b>100% identical</b> — same content,
same size, byte for byte. These are safe to clean up because every copy
is exactly the same.</p>

<h4>How to use this tab:</h4>
<ol>
  <li><b>Filter</b> — Use the dropdown at the top to focus on specific types:
    <ul>
      <li><b>All</b> — Show everything.</li>
      <li><b>Source-Destination</b> — Files that exist in both your source
          and destination folders.</li>
      <li><b>Normal Scan</b> — Duplicates found in regular folder scans.</li>
    </ul>
  </li>
  <li><b>Click a group</b> on the left to see all identical copies on the right.</li>
  <li><b>Choose a Keeper</b> — Check the box next to the file you want to keep.
      The app suggests a keeper based on your folder settings, but you can always
      change it.</li>
  <li><b>Take action</b> on the non-keeper copies:
    <ul>
      <li><b>Backup Selected</b> — Moves copies to your backup folder. Safe —
          you can undo this later from the History tab.</li>
      <li><b>Send to Trash</b> — Sends copies to the Recycle Bin. You can
          restore them from the Recycle Bin if needed.</li>
      <li><b>Permanent Delete</b> — Deletes copies forever. This requires
          extra confirmation to prevent accidents.</li>
    </ul>
  </li>
</ol>

<h4>Right-click options:</h4>
<p>Right-click any file in the details panel to <b>open</b> it or
<b>reveal it in your file explorer</b> to verify it's the right file.</p>

<h4>Safety features:</h4>
<ul>
  <li>You can <b>never delete all copies</b> — at least one is always kept.</li>
  <li>Files in <b>protected folders</b> won't be suggested for removal.</li>
  <li>The app checks that files haven't changed since the scan before acting.</li>
</ul>
"""

HELP_SIMILAR_MEDIA = """
<h3>🖼️ Similar Media — Find Look-Alike Photos & Videos</h3>

<p>This tab finds photos and videos that <b>look alike</b> but aren't
necessarily identical. This catches things like:</p>
<ul>
  <li>Burst shots (rapid-fire photos of the same scene)</li>
  <li>Same photo but slightly cropped, resized, or rotated</li>
  <li>Photos with minor color or brightness adjustments</li>
  <li>Similar video clips</li>
</ul>

<p><b>Important:</b> These are <b>candidates</b>, not confirmed duplicates.
Always review them visually before taking action.</p>

<h4>Similarity Threshold:</h4>
<p>Use the slider at the top to control how strict the matching is:</p>
<ul>
  <li><b>Higher % (e.g. 90%)</b> — Shows only very close matches. Fewer results,
      higher confidence.</li>
  <li><b>Lower % (e.g. 60%)</b> — Shows more potential matches, including
      looser similarities. More results to review.</li>
</ul>

<h4>Side-by-Side Preview:</h4>
<p>Click a cluster on the left, then click files on the right to see them
side-by-side. The app shows you both images so you can compare them visually.</p>

<h4>Taking action:</h4>
<ol>
  <li>Select the file(s) you want to remove in the details table.</li>
  <li>Click <b>Backup</b>, <b>Trash</b>, or <b>Permanent Delete</b>.</li>
  <li>If a match isn't actually similar, click <b>"Mark as Not Similar"</b>
      to hide it from future results.</li>
</ol>

<h4>Performance note:</h4>
<p>Similar-media scanning takes longer than exact duplicate checking because
the app needs to analyze what each image or video looks like. For very large
photo libraries, consider scanning smaller sets of folders at a time.</p>
"""

HELP_HISTORY = """
<h3>📋 History — See What's Been Done</h3>

<p>The History tab keeps a complete record of everything the app has done
to your files. Nothing happens without being logged here.</p>

<h4>Cleanup Actions tab:</h4>
<ul>
  <li>Shows every batch of backups, trash, or delete operations.</li>
  <li>Click a batch to see details — which files were affected, where backups
      went, and whether any errors occurred.</li>
  <li><b>Undo Backup</b> — If you backed up files and changed your mind,
      click "Undo Backup" to move them back to their original locations.
      This only works if the backup files still exist.</li>
</ul>

<h4>Scan Sessions tab:</h4>
<ul>
  <li>Shows when scans were run, how long they took, and their status
      (completed, cancelled, or interrupted).</li>
  <li>Click a session to see any files that were <b>skipped</b> during
      that scan — for example, files the app couldn't read due to permissions
      or unsupported formats.</li>
</ul>
"""

HELP_SETTINGS = """
<h3>⚙️ Settings — Customize the App</h3>

<h4>Database Configuration:</h4>
<ul>
  <li><b>Database File Location</b> — Shows where the app stores its index
      data. This is where the app remembers all the file information so
      rescans are fast.</li>
  <li><b>Reset &amp; Rebuild Database</b> — Use this if something seems wrong
      with the app's index. It clears all scan data and starts fresh, but
      keeps your folder configurations. You'll need to re-scan afterward.</li>
</ul>

<h4>Scanner Options:</h4>
<ul>
  <li><b>Concurrent Worker Threads</b> — How many files the app processes
      at the same time. Higher numbers = faster scanning but uses more
      computer resources. Start with 4 and adjust if needed.</li>
  <li><b>CPU/Disk Throttle Delay</b> — Adds a small pause between operations
      to reduce the load on your computer. Set to 0 for fastest scanning,
      or increase if your computer feels sluggish during scans.</li>
  <li><b>Default Cleanup Action</b> — What happens by default when you clean
      up duplicates. "Move to OS Trash" is the safest option.</li>
  <li><b>Include/Exclude Extensions</b> — Choose which file types to scan.
      Leave empty to scan everything. Add extensions like <code>.jpg, .png</code>
      to scan only those types, or exclude types like <code>.tmp, .log</code>.</li>
</ul>
"""

# ──────────────────────────────────────────────────────────────────────
# Full help guide content for the Help tab
# ──────────────────────────────────────────────────────────────────────

HELP_GETTING_STARTED = """
<h2>🚀 Getting Started</h2>

<p>DuplicateManager helps you find and clean up duplicate files on your computer.
It can find both <b>exact copies</b> (identical files) and <b>similar-looking</b>
photos and videos.</p>

<h3>Quick Start — 3 Simple Steps:</h3>
<ol>
  <li><b>Go to the Dashboard tab</b> and click <b>"Scan a Folder Now..."</b>
      Pick a folder you want to check for duplicates.</li>
  <li><b>Wait for the scan to finish.</b> You'll see a progress bar showing
      what the app is doing. This can take a few minutes for large folders.</li>
  <li><b>Review the results</b> in the <b>Exact Duplicates</b> or
      <b>Similar Media</b> tabs. Choose which copies to keep and what to
      do with the rest.</li>
</ol>
"""

HELP_HOW_IT_WORKS = """
<h2>🔧 How It Works</h2>

<p>When you scan a folder, the app goes through several steps:</p>

<ol>
  <li><b>Scanning</b> — The app walks through every file in your selected
      folders and records basic information (name, size, location).</li>
  <li><b>Indexing</b> — For files that are the same size (potential duplicates),
      the app reads and "fingerprints" the file contents to check if they're
      truly identical.</li>
  <li><b>Similarity Analysis</b> — For photos and videos, the app also
      creates a visual fingerprint to find files that look similar even if
      they're not exactly identical.</li>
  <li><b>Grouping</b> — Finally, the app groups the results so you can
      review them easily.</li>
</ol>

<h3>Resumable Scans</h3>
<p>All progress is saved to a database on your computer. If you cancel a
scan or your computer shuts down, the app picks up where it left off next
time — it won't redo work it's already completed.</p>
"""

HELP_SAFETY = """
<h2>🛡️ Safety Features</h2>

<p>DuplicateManager is designed to protect your files. Here's how:</p>

<ul>
  <li><b>Always keeps at least one copy</b> — You can never accidentally
      delete ALL copies of a file. The app blocks this.</li>
  <li><b>Protected folders</b> — Mark important folders as "Never Delete"
      and the app won't suggest removing files from them.</li>
  <li><b>Trash by default</b> — When you remove files, they go to the
      Recycle Bin (Windows) or Trash (Mac/Linux) by default. You can
      restore them if you change your mind.</li>
  <li><b>Backup option</b> — Instead of deleting, you can move duplicates
      to a backup folder. You can undo this later from the History tab.</li>
  <li><b>Permanent delete requires typing DELETE</b> — To permanently
      delete files (no recovery), you must type "DELETE" as an extra
      safety step.</li>
  <li><b>File change detection</b> — Before any action, the app verifies
      that files haven't been modified since the scan. If a file has changed,
      the action is blocked.</li>
  <li><b>Full history</b> — Every action is logged. You can always see
      what was done and when.</li>
</ul>
"""

HELP_GLOSSARY = """
<h2>📖 Glossary</h2>

<table style="border-collapse: collapse; width: 100%;">
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc; width: 30%;">Exact Duplicate</td>
    <td style="padding: 8px;">Two or more files that are 100% identical — same content, same size,
        byte for byte. These are completely safe to clean up.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Similar Candidate</td>
    <td style="padding: 8px;">Photos or videos that look alike but aren't necessarily identical.
        Always review these visually before taking action.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Keeper</td>
    <td style="padding: 8px;">The copy you choose to keep when duplicates are found.
        The app suggests one based on your settings, but you can always override it.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Protected Folder</td>
    <td style="padding: 8px;">A folder marked "Never Delete" — files in this folder won't be
        automatically selected for removal. Think of it as a safety lock.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Source Folder</td>
    <td style="padding: 8px;">Your "master" or "original" copies. The app prefers to keep
        files from source folders.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Destination Folder</td>
    <td style="padding: 8px;">A folder where copies may have ended up, like a backup drive
        or export folder.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Backup Root</td>
    <td style="padding: 8px;">The folder where duplicate files are moved when you choose
        "Backup" instead of deleting. The original folder structure is preserved inside.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Similarity Score</td>
    <td style="padding: 8px;">A percentage (0-100%) showing how similar two photos/videos look.
        Higher = more similar. 100% would be identical.</td>
  </tr>
  <tr style="border-bottom: 1px solid #333;">
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Scan Session</td>
    <td style="padding: 8px;">One run of the scanning process. Each time you click "Scan",
        it creates a new session that's logged in the History tab.</td>
  </tr>
  <tr>
    <td style="padding: 8px; font-weight: bold; color: #bb86fc;">Throttle</td>
    <td style="padding: 8px;">A setting that slows down scanning to reduce the load on your
        computer. Useful if your computer feels sluggish during scans.</td>
  </tr>
</table>
"""

HELP_FAQ = """
<h2>❓ Frequently Asked Questions</h2>

<h4>Q: Is it safe to delete the duplicates the app finds?</h4>
<p><b>For Exact Duplicates:</b> Yes! These files are 100% identical. Keeping
one copy is all you need. The app always ensures at least one copy is kept.</p>
<p><b>For Similar Media:</b> Always review these visually first. The app finds
files that LOOK similar, but they might be different photos you want to keep
(e.g., two similar but different poses).</p>

<h4>Q: What if I accidentally delete the wrong file?</h4>
<p>Don't panic! By default, files go to the <b>Recycle Bin / Trash</b>,
so you can restore them. If you used <b>Backup</b> mode, go to the
<b>History tab</b> and click <b>"Undo Backup"</b> to restore files.</p>

<h4>Q: Can I stop a scan and come back later?</h4>
<p>Yes! Click <b>Cancel</b> or <b>Pause</b> at any time. All progress is
saved. When you scan again, the app picks up where it left off without
redoing completed work.</p>

<h4>Q: Why does similar-media scanning take so long?</h4>
<p>Finding similar-looking photos requires the app to analyze what each
image looks like, which is much more work than just comparing file contents.
For large photo libraries, try scanning smaller sets of folders at a time.</p>

<h4>Q: What's the difference between "Backup" and "Send to Trash"?</h4>
<ul>
  <li><b>Backup</b> — Moves files to a folder you choose. You can undo this
      from the History tab. The original folder structure is preserved.</li>
  <li><b>Send to Trash</b> — Sends files to the Recycle Bin (Windows) or Trash
      (Mac/Linux). You can restore them from there.</li>
</ul>

<h4>Q: What does "Protected" mean for a folder?</h4>
<p>A protected folder has a "safety lock" — the app will never automatically
suggest removing files from it. You can still manually choose to remove them,
but the app won't pick them by default.</p>

<h4>Q: Can I scan network drives or external hard drives?</h4>
<p>Yes! The app supports network drives, USB drives, and external hard drives.
Note that network drives may be slower and the Recycle Bin might not work
on them — the app will warn you about this.</p>

<h4>Q: How do I reset everything and start fresh?</h4>
<p>Go to <b>Settings</b> and click <b>"Reset & Rebuild Database"</b>.
This clears all scan data but keeps your folder configurations. You'll
need to re-scan your folders afterward.</p>
"""
