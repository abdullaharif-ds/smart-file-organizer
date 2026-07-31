# 🗂️ File Organizer (CLI)

**Synent Technologies Internship — Task 5 (Intermediate Level)**

A Python command-line tool that automatically organizes messy folders by sorting files into category folders — `Images`, `Documents`, `Videos`, `Music`, `Archives`, `Code`, and `Others` — based on file extension.

## ✨ Features

- 📁 Automatically creates category folders if they don't exist
- 🔍 **Dry-run mode** — preview exactly what will be moved before it happens
- 🛡️ **Duplicate-safe** — never overwrites a file; renames as `file_1.jpg`, `file_2.jpg`, etc.
- 📊 Prints a clean summary of how many files went into each category
- 📝 Logs every action to `organizer_log.txt` (timestamped)
- ⚙️ Built entirely with Python's standard library (`os`, `shutil`, `argparse`, `logging`)

## 🧠 How It Works

1. The script scans the target directory (non-recursively — it won't touch existing subfolders).
2. Each file's extension is matched against a category map (e.g. `.jpg` → Images, `.pdf` → Documents).
3. If a matching category folder doesn't exist, it's created automatically.
4. The file is moved into its category folder. If a file with the same name already exists there, a number is appended so nothing is overwritten.
5. A summary report is printed showing how many files were sorted into each category.

## 📦 Requirements

- Python 3.7+
- No external packages needed (uses only the standard library)

## 🚀 Usage

```bash
# Organize the current directory
python file_organizer.py

# Organize a specific folder
python file_organizer.py /path/to/messy/folder

# Preview changes without moving anything (recommended first run!)
python file_organizer.py /path/to/messy/folder --dry-run

# Run without writing a log file
python file_organizer.py /path/to/messy/folder --no-log-file
```

### Example Output

```
==================================================
        🗂️  PYTHON FILE ORGANIZER  🗂️
==================================================

📂 Scanning directory: test_folder
🕒 Run time: 2026-07-28 16:55:24
🔍 Mode: LIVE RUN

✅ Moved: photo1.jpg          -> Images/photo1.jpg
✅ Moved: report.pdf          -> Documents/report.pdf
✅ Moved: movie.mp4           -> Videos/movie.mp4
✅ Moved: song.mp3            -> Music/song.mp3

📊 Summary
------------------------------
Documents      : 1 file(s)
Images         : 1 file(s)
Music          : 1 file(s)
Videos         : 1 file(s)
------------------------------
Total files processed: 4
```

## 📂 Category Mapping

| Category  | Extensions |
|-----------|-----------|
| Images    | .jpg, .jpeg, .png, .gif, .bmp, .svg, .webp, .tiff, .ico |
| Documents | .pdf, .doc, .docx, .txt, .xlsx, .xls, .ppt, .pptx, .csv, .odt, .rtf |
| Videos    | .mp4, .mkv, .avi, .mov, .wmv, .flv, .webm |
| Music     | .mp3, .wav, .aac, .flac, .ogg, .m4a |
| Archives  | .zip, .rar, .7z, .tar, .gz |
| Code      | .py, .java, .js, .html, .css, .cpp, .c, .json, .xml |
| Others    | Anything that doesn't match the above |

## 🏗️ Project Structure

```
synent-task5-fileorganizer-yourname/
│
├── file_organizer.py   # Main script
└── README.md           # This file
```

## 👤 Author

**Abdullah Arif** — Synent Technologies Python Programming Internship

---
*Tagged: @Synent Technologies | #internship #python #programming #technology*
