# Project Report — File Organizer

**Intern:** Abdullah Arif
**Internship:** Synent Technologies — Python Development Internship
**Task:** Task 5 — Intermediate Level
**Repository:** synent-task5-fileorganizer-abdullaharif

---

## 1. Objective

To build a Python script that automatically organizes files within a directory into category subfolders (Images, Documents, Videos, Music, Archives, Code, Others) based on file extension, using the `os` and `shutil` modules.

## 2. Requirements Covered

| Requirement | Status |
|---|---|
| Use os and shutil modules | ✅ |
| Sort files by type (Images, Docs, Videos) | ✅ (plus Music, Archives, Code, Others) |
| Create folders automatically | ✅ |
| Clean directory structure as output | ✅ |

## 3. Methodology / Approach

The script is organized into clear functional steps:

1. **Category mapping** — a dictionary (`CATEGORY_MAP`) maps each category name (e.g. `"Images"`) to a list of associated file extensions (e.g. `.jpg`, `.png`). This makes the categorization rules easy to see and extend.
2. **`get_category(extension)`** — looks up which category a given file extension belongs to; anything not matched falls into an `"Others"` category rather than being skipped.
3. **`get_unique_destination(folder, filename)`** — before moving a file, checks whether a file with the same name already exists in the destination folder. If so, it appends a numeric suffix (e.g. `photo_1.jpg`) so that no existing file is ever silently overwritten.
4. **`organize_folder(target_dir, dry_run, logger)`** — the core logic:
   - Scans all entries in the target directory (skipping subdirectories, so it doesn't re-process folders it just created)
   - Determines each file's category
   - Creates the category folder if it doesn't exist (`os.makedirs(..., exist_ok=True)`)
   - Moves the file using `shutil.move()`
   - Logs every action
5. **Dry-run mode** (`--dry-run` flag) — lets the user preview exactly what would be moved and where, without actually touching any files. This was included as a safety feature so users can verify behavior before committing to changes.
6. **Logging** — all actions are printed to the console and optionally written to `organizer_log.txt` with timestamps, using Python's built-in `logging` module.
7. **CLI interface** — built with `argparse`, allowing the user to specify a target directory and flags (`--dry-run`, `--no-log-file`) from the command line.

## 4. Testing Performed

The script was tested against a mock folder containing a mix of file types (`.jpg`, `.png`, `.pdf`, `.txt`, `.mp4`, `.mp3`, `.zip`, `.py`, `.csv`, and an unrecognized `.xyz` extension):

- **Dry-run test** — confirmed the script correctly reported what *would* happen without moving any files.
- **Live run test** — confirmed files were correctly moved into their respective category folders, and folders were created automatically where they didn't already exist.
- **Duplicate filename test** — placed a file with the same name in both the source folder and an existing destination folder; confirmed the script renamed the incoming file (e.g. `photo1_1.jpg`) instead of overwriting the original.
- **Unknown extension test** (`.xyz`) — confirmed it was correctly placed into the `Others` folder rather than causing an error.

## 5. Output

Running the script transforms a cluttered, mixed-file directory into a clean structure such as:

```
target_folder/
├── Images/
├── Documents/
├── Videos/
├── Music/
├── Archives/
├── Code/
└── Others/
```

with a printed summary showing how many files were sorted into each category.

## 6. Conclusion

This task strengthened practical file-system handling in Python — safely reading, moving, and organizing real files on disk — along with defensive programming practices like dry-run previews and duplicate-safe moves, which are important for any tool that modifies a user's files.
