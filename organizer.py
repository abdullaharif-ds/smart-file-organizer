#!/usr/bin/env python3
"""
File Organizer 2.0
==================
Synent Technologies Python Programming Internship - Task 5
Author: Abdullah Arif

Sorts the files in a folder into category sub-folders (Images, Documents, ...).

Safety guarantees
  * Never overwrites: name clashes become "report (1).pdf", "report (2).pdf", ...
  * SHA-256 duplicate detection: byte-identical files go to _Duplicates/
    (or are left alone with --skip-duplicates).
  * Every move is recorded in .organizer_history.json so --undo can restore it.
  * --dry-run previews everything without touching the disk.

Examples
  python organizer.py --path ~/Downloads --dry-run
  python organizer.py --path ~/Downloads --by-date
  python organizer.py --path ~/Downloads --undo
  python organizer.py --path ~/Downloads --watch
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

HISTORY_FILE = ".organizer_history.json"
CONFIG_NAME = "config.json"
DUPLICATES_DIR = "_Duplicates"
DEFAULT_CATEGORY = "Others"
TEMP_SUFFIXES = {".crdownload", ".part", ".tmp", ".download"}

# Used when config.json is missing or invalid.
DEFAULT_RULES: dict[str, list[str]] = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt",
                  ".xls", ".xlsx", ".ppt", ".pptx"],
    "Videos": [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".webm"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code_and_Data": [".py", ".ipynb", ".js", ".html", ".css", ".cpp", ".c",
                      ".java", ".csv", ".json", ".xml", ".sql"],
}

log = logging.getLogger("organizer")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
@dataclass
class Stats:
    scanned: int = 0
    moved: int = 0
    duplicates: int = 0
    skipped: int = 0
    errors: int = 0


def _normalise_ext(ext: str) -> str:
    ext = ext.strip().lower()
    return ext if ext.startswith(".") else f".{ext}"


def load_rules(config_path: Path) -> tuple[dict[str, str], str]:
    """Return ({extension: category}, default_category), falling back to defaults."""
    categories: dict[str, list[str]] = DEFAULT_RULES
    default = DEFAULT_CATEGORY
    if config_path.is_file():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            categories = {name: [_normalise_ext(e) for e in exts]
                          for name, exts in data["categories"].items()}
            default = str(data.get("default_category", DEFAULT_CATEGORY))
            log.info("Loaded rules from %s", config_path)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            log.warning("[WARN] Invalid %s (%s) - using built-in defaults.", config_path.name, exc)
    else:
        log.info("No %s found - using built-in defaults.", CONFIG_NAME)
    return {e: cat for cat, exts in categories.items() for e in exts}, default


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    """Hash a file in chunks so large files never fill memory."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def unique_destination(dest: Path, reserved: set[Path]) -> Path:
    """Return dest, or 'name (1).ext', 'name (2).ext'... if it is already taken."""
    candidate, n = dest, 0
    while candidate.exists() or candidate in reserved:
        n += 1
        candidate = dest.with_name(f"{dest.stem} ({n}){dest.suffix}")
    return candidate


# --------------------------------------------------------------------------- #
# Organizer
# --------------------------------------------------------------------------- #
class Organizer:
    def __init__(self, root: Path, ext_map: dict[str, str], default_category: str, *,
                 dry_run: bool = False, by_date: bool = False,
                 skip_duplicates: bool = False, settle: float = 0.0) -> None:
        self.root = root
        self.ext_map = ext_map
        self.default_category = default_category
        self.dry_run = dry_run
        self.by_date = by_date
        self.skip_duplicates = skip_duplicates
        self.settle = settle  # ignore files modified within the last N seconds (watch mode)
        self.stats = Stats()
        self.plan: list[tuple[str, str, str]] = []
        self.history: list[dict[str, str]] = []
        self._reserved: set[Path] = set()
        self._hashes: dict[Path, dict[str, Path]] = {}

    # -- scanning ----------------------------------------------------------- #
    def _candidates(self) -> list[Path]:
        now = time.time()
        files = [p for p in self.root.iterdir() if p.is_file()]
        if self.settle:
            files = [p for p in files if now - p.stat().st_mtime >= self.settle]
        return sorted(files, key=lambda p: p.name.lower())

    @staticmethod
    def _skip_reason(path: Path) -> str | None:
        if path.name.startswith("."):
            return "hidden file"
        if path.suffix.lower() in TEMP_SUFFIXES:
            return "partial download"
        if path.name in {CONFIG_NAME, Path(__file__).name}:
            return "organizer file"
        return None

    def _hash_index(self, folder: Path) -> dict[str, Path]:
        """Hashes of everything already inside a category folder (built once, lazily)."""
        if folder not in self._hashes:
            index: dict[str, Path] = {}
            if folder.is_dir():
                for p in sorted(folder.rglob("*")):
                    if p.is_file():
                        try:
                            index.setdefault(sha256_of(p), p)
                        except OSError as exc:
                            log.warning("[WARN] Cannot hash %s: %s", p, exc)
            self._hashes[folder] = index
        return self._hashes[folder]

    # -- moving ------------------------------------------------------------- #
    def _relocate(self, src: Path, folder: Path) -> tuple[Path, bool]:
        dest = unique_destination(folder / src.name, self._reserved)
        self._reserved.add(dest)
        if not self.dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))
            self.history.append({
                "source": src.relative_to(self.root).as_posix(),
                "destination": dest.relative_to(self.root).as_posix(),
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })
        return dest, dest.name != src.name

    def _record(self, kind: str, src: Path, dest: Path | None, note: str = "") -> None:
        target = dest.relative_to(self.root).as_posix() if dest else note
        self.plan.append((kind, src.name, target))
        if not self.dry_run:
            extra = f"  ({note})" if note and dest else ""
            log.info("%s %s -> %s%s", f"[{kind}]".ljust(12), src.name, target, extra)

    def process(self, src: Path) -> None:
        self.stats.scanned += 1
        reason = self._skip_reason(src)
        if reason:
            self.stats.skipped += 1
            self._record("SKIP", src, None, reason)
            return
        try:
            category = self.ext_map.get(src.suffix.lower(), self.default_category)
            cat_dir = self.root / category
            digest = sha256_of(src)
            index = self._hash_index(cat_dir)

            if digest in index:  # exact byte-for-byte duplicate
                original = index[digest].relative_to(self.root).as_posix()
                if self.skip_duplicates:
                    self.stats.skipped += 1
                    self._record("SKIP", src, None, f"duplicate of {original}")
                    return
                dest, _ = self._relocate(src, self.root / DUPLICATES_DIR)
                self.stats.duplicates += 1
                self._record("DUPLICATE", src, dest, f"identical to {original}")
                return

            folder = cat_dir
            if self.by_date:
                m = datetime.fromtimestamp(src.stat().st_mtime)
                folder = cat_dir / f"{m:%Y}" / f"{m:%m}"
            dest, renamed = self._relocate(src, folder)
            index[digest] = dest
            self.stats.moved += 1
            self._record("RENAME" if renamed else "MOVE", src, dest,
                         "name already taken" if renamed else "")
        except (OSError, shutil.Error) as exc:
            self.stats.errors += 1
            log.error("[ERROR]     %s: %s", src.name, exc)

    def run(self) -> None:
        for src in self._candidates():
            self.process(src)
        if self.dry_run:
            self.print_plan()
        elif self.history:
            self._save_history()

    # -- reporting / persistence -------------------------------------------- #
    def print_plan(self) -> None:
        if not self.plan:
            print("Nothing to organize.")
            return
        width = max(len(name) for _, name, _ in self.plan)
        print(f"\n{'ACTION':<10}  {'FILE':<{width}}  DESTINATION")
        print(f"{'-' * 10}  {'-' * width}  {'-' * 30}")
        for kind, name, target in self.plan:
            print(f"{kind:<10}  {name:<{width}}  {target}")

    def print_summary(self) -> None:
        s = self.stats
        print("\n[SUMMARY]" + ("  (dry run - no files were changed)" if self.dry_run else ""))
        print(f"  Total Scanned       : {s.scanned}")
        print(f"  Moved               : {s.moved}")
        print(f"  Duplicates Isolated : {s.duplicates}")
        print(f"  Skipped             : {s.skipped}")
        print(f"  Errors              : {s.errors}")

    def _save_history(self) -> None:
        path = self.root / HISTORY_FILE
        moves: list[dict[str, str]] = []
        if path.is_file():
            try:
                moves = json.loads(path.read_text(encoding="utf-8")).get("moves", [])
            except (OSError, ValueError):
                log.warning("[WARN] Existing history unreadable - starting a new one.")
        moves.extend(self.history)
        path.write_text(json.dumps({"version": 1, "moves": moves}, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------- #
# Undo & watch
# --------------------------------------------------------------------------- #
def undo(root: Path, dry_run: bool = False) -> int:
    """Reverse every recorded move (newest first) and prune now-empty folders."""
    manifest = root / HISTORY_FILE
    if not manifest.is_file():
        print("[UNDO] Nothing to undo - no history found.")
        return 0
    try:
        moves = json.loads(manifest.read_text(encoding="utf-8")).get("moves", [])
    except (OSError, ValueError) as exc:
        log.error("[ERROR] Cannot read %s: %s", HISTORY_FILE, exc)
        return 1

    restored, failed, touched = 0, [], set()
    reserved: set[Path] = set()
    for rec in reversed(moves):
        src, dst = root / rec["source"], root / rec["destination"]
        if not dst.exists():
            log.warning("[WARN] %s is gone - cannot restore.", rec["destination"])
            failed.append(rec)
            continue
        target = unique_destination(src, reserved)  # original spot may be taken again
        reserved.add(target)
        print(f"{'[UNDO]'.ljust(12)} {rec['destination']} -> {target.relative_to(root).as_posix()}")
        if not dry_run:
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(target))
            except (OSError, shutil.Error) as exc:
                log.error("[ERROR] %s: %s", rec["destination"], exc)
                failed.append(rec)
                continue
            touched.add(dst.parent)
        restored += 1

    if not dry_run:
        for folder in sorted(touched, key=lambda p: len(p.parts), reverse=True):
            while folder != root and root in folder.parents and folder.is_dir() \
                    and not any(folder.iterdir()):
                folder.rmdir()
                folder = folder.parent
        if failed:
            manifest.write_text(json.dumps({"version": 1, "moves": failed[::-1]}, indent=2),
                                encoding="utf-8")
        else:
            manifest.unlink()
    print(f"\n[SUMMARY]  Restored: {restored}   Could not restore: {len(failed)}"
          + ("  (dry run)" if dry_run else ""))
    return 1 if failed else 0


def watch(root: Path, make_organizer, interval: float) -> int:
    """Poll the folder and organize new files until Ctrl+C."""
    print(f"Watching {root}  (every {interval:g}s) - press Ctrl+C to stop.")
    try:
        while True:
            org = make_organizer()
            org.run()
            if org.stats.scanned:
                org.print_summary()
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped watching. Goodbye!")
        return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Safely organize a folder by file type.")
    p.add_argument("--path", default=".", help="folder to organize (default: current folder)")
    p.add_argument("--dry-run", action="store_true", help="preview moves without changing anything")
    p.add_argument("--undo", action="store_true", help="restore files using .organizer_history.json")
    p.add_argument("--by-date", action="store_true", help="group files into YYYY/MM sub-folders")
    p.add_argument("--watch", action="store_true", help="keep running and organize new files")
    p.add_argument("--skip-duplicates", action="store_true",
                   help="leave duplicates in place instead of moving them to _Duplicates/")
    p.add_argument("--config", help=f"path to a rules file (default: {CONFIG_NAME} next to this script)")
    p.add_argument("--interval", type=float, default=3.0, help="seconds between scans in --watch mode")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        log.error("[ERROR] Not a folder: %s", root)
        return 2
    if args.undo:
        return undo(root, args.dry_run)

    config = Path(args.config) if args.config else Path(__file__).with_name(CONFIG_NAME)
    ext_map, default = load_rules(config)

    def make(settle: float = 0.0) -> Organizer:
        return Organizer(root, ext_map, default, dry_run=args.dry_run, by_date=args.by_date,
                         skip_duplicates=args.skip_duplicates, settle=settle)

    if args.watch:
        return watch(root, lambda: make(settle=2.0), args.interval)

    org = make()
    org.run()
    org.print_summary()
    return 1 if org.stats.errors else 0


if __name__ == "__main__":
    sys.exit(main())
