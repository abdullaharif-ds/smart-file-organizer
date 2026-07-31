"""
File Organizer
---------------
Automatically organizes files in a target directory into category folders
(Images, Documents, Videos, Music, Archives, Code, Others) based on file
extension.

Author: Abdullah Arif
Task: Synent Technologies Internship - Task 5 (Intermediate)

Modules used: os, shutil, argparse, logging
"""

import os
import shutil
import argparse
import logging
from datetime import datetime

# ---------------------------------------------------------------------------
# Configuration: map each category to the file extensions that belong to it
# ---------------------------------------------------------------------------
CATEGORY_MAP = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".tiff", ".ico"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".xlsx", ".xls", ".ppt",
                  ".pptx", ".csv", ".odt", ".rtf"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Music": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code": [".py", ".java", ".js", ".html", ".css", ".cpp", ".c", ".json", ".xml"],
}

OTHERS_FOLDER = "Others"


def setup_logger(log_to_file: bool = True) -> logging.Logger:
    """Configure and return a logger that prints to console (and optionally a file)."""
    logger = logging.getLogger("file_organizer")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    if log_to_file:
        file_handler = logging.FileHandler("organizer_log.txt")
        file_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
        logger.addHandler(file_handler)

    return logger


def get_category(extension: str) -> str:
    """Return the category folder name for a given file extension."""
    extension = extension.lower()
    for category, extensions in CATEGORY_MAP.items():
        if extension in extensions:
            return category
    return OTHERS_FOLDER


def get_unique_destination(destination_folder: str, filename: str) -> str:
    """
    If a file with the same name already exists in the destination folder,
    append a counter to the filename so nothing gets overwritten.
    e.g. photo.jpg -> photo_1.jpg -> photo_2.jpg
    """
    base, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1

    while os.path.exists(os.path.join(destination_folder, candidate)):
        candidate = f"{base}_{counter}{ext}"
        counter += 1

    return os.path.join(destination_folder, candidate)


def organize_folder(target_dir: str, dry_run: bool = False, logger: logging.Logger = None) -> dict:
    """
    Organize all files in target_dir into category subfolders.

    Returns a summary dict: {category_name: count_of_files_moved}
    """
    if logger is None:
        logger = setup_logger()

    if not os.path.isdir(target_dir):
        logger.error(f"❌ Error: '{target_dir}' is not a valid directory.")
        return {}

    summary = {}
    entries = os.listdir(target_dir)

    logger.info(f"\n📂 Scanning directory: {target_dir}")
    logger.info(f"🕒 Run time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"🔍 Mode: {'DRY RUN (no files will be moved)' if dry_run else 'LIVE RUN'}\n")

    for entry in entries:
        entry_path = os.path.join(target_dir, entry)

        # Skip directories (including any category folders we've already created)
        if os.path.isdir(entry_path):
            continue

        # Skip the log file itself if it lives in the same folder
        if entry == "organizer_log.txt":
            continue

        _, extension = os.path.splitext(entry)
        if not extension:
            category = OTHERS_FOLDER
        else:
            category = get_category(extension)

        category_path = os.path.join(target_dir, category)

        if not dry_run:
            os.makedirs(category_path, exist_ok=True)
            destination = get_unique_destination(category_path, entry)
            shutil.move(entry_path, destination)
            logger.info(f"✅ Moved: {entry:<40} -> {category}/{os.path.basename(destination)}")
        else:
            logger.info(f"👉 Would move: {entry:<40} -> {category}/")

        summary[category] = summary.get(category, 0) + 1

    return summary


def print_summary(summary: dict, logger: logging.Logger):
    logger.info("\n📊 Summary")
    logger.info("-" * 30)
    if not summary:
        logger.info("No files found to organize.")
        return
    total = 0
    for category, count in sorted(summary.items()):
        logger.info(f"{category:<15}: {count} file(s)")
        total += count
    logger.info("-" * 30)
    logger.info(f"Total files processed: {total}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Organize files in a directory into category folders "
                    "(Images, Documents, Videos, Music, Archives, Code, Others)."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        help="Path to the directory you want to organize (default: current directory)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would happen without actually moving any files",
    )
    parser.add_argument(
        "--no-log-file",
        action="store_true",
        help="Disable writing logs to organizer_log.txt",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    logger = setup_logger(log_to_file=not args.no_log_file)

    print("=" * 50)
    print("        🗂️  PYTHON FILE ORGANIZER  🗂️")
    print("=" * 50)

    summary = organize_folder(args.directory, dry_run=args.dry_run, logger=logger)
    print_summary(summary, logger)

    if args.dry_run:
        logger.info("\n💡 This was a dry run. Re-run without --dry-run to actually move files.")


if __name__ == "__main__":
    main()
