# File Organizer 2.0

A safe, configurable Python CLI that sorts a messy folder into tidy category folders, plus an interactive browser simulator you can try without installing anything.

Built by **Abdullah Arif** during the Synent Technologies Python Programming Internship (Task 5).

**Live demo:** https://abdullaharif-ds.github.io/synent-task5-fileorganizer-abdullaharif/

## Features

- **Rules live in `config.json`.** Edit extensions and folders without touching code. If the file is missing or invalid, built-in defaults are used.
- **Never overwrites.** A name clash becomes `report (1).pdf`, `report (2).pdf`, and so on.
- **SHA-256 duplicate detection.** Byte-identical files go to `_Duplicates/`, or stay put with `--skip-duplicates`.
- **Dry run.** Preview every planned move as a table before changing anything.
- **Full undo.** Every move is saved to `.organizer_history.json`, and `--undo` restores all of them and removes empty folders.
- **Watch mode.** Keep a folder tidy in real time. Stop with `Ctrl+C`.

## Installation

Requires Python 3.9 or newer. There are no third-party dependencies.

```bash
git clone https://github.com/abdullaharif-ds/synent-task5-fileorganizer-abdullaharif.git
cd synent-task5-fileorganizer-abdullaharif
python organizer.py --help
```

## Usage

```bash
python organizer.py --path ~/Downloads --dry-run   # preview only
python organizer.py --path ~/Downloads             # organize
python organizer.py --path ~/Downloads --undo      # restore everything
```

| Flag | What it does |
| --- | --- |
| `--path <dir>` | Folder to organize (default: current folder). |
| `--dry-run` | Show what would happen. Nothing on disk changes. Also works with `--undo`. |
| `--undo` | Reverse every move recorded in `.organizer_history.json`. |
| `--by-date` | Add `YYYY/MM` sub-folders (from file modified time), e.g. `Images/2026/03/`. |
| `--watch` | Keep running and organize new files. Files still being written are left alone. |
| `--skip-duplicates` | Leave duplicates where they are instead of moving them to `_Duplicates/`. |
| `--config <file>` | Use a different rules file. |
| `--interval <sec>` | Seconds between scans in `--watch` mode (default 3). |

Each run ends with a summary: Total Scanned, Moved, Duplicates Isolated, Skipped, Errors.

```
[MOVE]       photo_beach.jpg -> Images/photo_beach.jpg
[RENAME]     report.pdf -> Documents/report (1).pdf  (name already taken)
[DUPLICATE]  photo_beach_copy.jpg -> _Duplicates/photo_beach_copy.jpg  (identical to Images/photo_beach.jpg)
```

## Customizing rules

`config.json` maps folder names to extensions. Anything not listed goes to `default_category`.

```json
{
  "default_category": "Others",
  "categories": { "Images": [".jpg", ".png"], "Audio": [".mp3"] }
}
```

## Interactive demo (GitHub Pages)

`index.html`, `style.css` and `script.js` form a dependency-free simulator of the same logic on a virtual `~/Downloads` folder. You can:

- run a **dry run**, **run the organizer**, **undo**, or **reset**
- create your own files (for example `notes.sql` or `banner.psd`) and add extension rules
- watch the terminal log, the history manifest, and the source of `organizer.py` and `config.json`

To publish it: **Settings → Pages → Deploy from a branch → `main` / `(root)`**. To run it locally:

```bash
python -m http.server 8000   # then open http://localhost:8000
```

(The source viewer uses `fetch`, so open the page over `http://`, not by double-clicking the file.)

## Project structure

```
organizer.py   CLI tool
config.json    default extension rules
index.html     interactive demo
style.css
script.js
README.md
```

---
Abdullah Arif — Synent Technologies Python Internship
