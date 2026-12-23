"""Sniffer Bot - sorts loose files into the right Windows folders.

First run:  a guided setup asks which folders to tidy up and shows a preview.
Next runs:  the bot sorts the files, writes the log and closes.

Options:
  --setup      run the guided setup again
  --preview    show what would happen without touching any file
  --reset      delete the saved settings and disable automatic startup
"""
import argparse
import ctypes
import filecmp
import json
import os
import re
import shutil
import stat
import sys
import time
import uuid
import winreg
from collections import namedtuple
from datetime import datetime
from pathlib import Path

APP_NAME = "Sniffer Bot"
APP_ID = "ProjectArchiveSnifferBot"
CONFIG_FILE = Path(os.environ["APPDATA"]) / APP_ID / "config.json"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
LOG_NAME = "bot_log.json"
LOG_LIMIT = 5000

EXTENSIONS = {
    "videos": [".mp4", ".mov", ".avchd", ".mkv", ".avi", ".webm"],
    "pictures": [".jpg", ".jpeg", ".png", ".webp", ".gif", ".jxr", ".heic"],
    "music": [".mp3", ".wav", ".flac", ".m4a"],
    "documents": [".txt", ".pdf", ".docx", ".xlsx", ".pptx"],
    "python": [".py"],
    "archives": [".zip", ".rar", ".7z"],
}
UNFINISHED_DOWNLOADS = {".crdownload"}

RECENT_SECONDS = 60                     # the file may still be in the middle of a copy
ABANDONED_SECONDS = 24 * 60 * 60        # an unfinished download this old is abandoned
COPY_NAME = re.compile(r"(.+?) ?\(\d+\)")  # "photo (2)" -> "photo"

# Windows identifiers of the personal folders: they work in every language
# and also when a folder was moved to OneDrive or to another drive.
KNOWN_FOLDERS = {
    "downloads": "374DE290-123F-4565-9164-39C4925E467B",
    "documents": "FDD39AD0-238F-46AF-ADB4-6C85480369C7",
    "pictures": "33E28130-4E1E-4676-835A-98395C3BC3BB",
    "music": "4BD8D571-6D19-48D3-BE97-422220080E43",
    "videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC",
}

# target is the destination folder, or None for the Recycle Bin
Action = namedtuple("Action", "label file target")


def known_folder(name):
    folder_id = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(KNOWN_FOLDERS[name]).bytes_le)
    result = ctypes.c_wchar_p()
    error = ctypes.windll.shell32.SHGetKnownFolderPath(
        ctypes.byref(folder_id), 0, None, ctypes.byref(result))
    try:
        if error:
            raise OSError(f"Windows could not find the {name} folder.")
        return Path(result.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(result)


# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------

def default_config():
    documents = known_folder("documents")
    return {
        "sources": [str(known_folder("downloads"))],
        "destinations": {
            "videos": str(known_folder("videos")),
            "pictures": str(known_folder("pictures")),
            "music": str(known_folder("music")),
            "documents": str(documents),
            "python": str(documents / "Python Projects"),
            "archives": str(documents / "Archives"),
        },
        "log_file": str(documents / LOG_NAME),
    }


def load_config():
    try:
        config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if config["sources"] and config["log_file"] and set(EXTENSIONS) <= set(config["destinations"]):
            return config
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def save_config(config):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def set_autostart(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            interpreter = pythonw if pythonw.exists() else Path(sys.executable)
            command = f'"{interpreter}" "{Path(__file__).resolve()}"'
            winreg.SetValueEx(key, APP_ID, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, APP_ID)
            except FileNotFoundError:
                pass


# --------------------------------------------------------------------------
# Choosing what to do (nothing is touched here)
# --------------------------------------------------------------------------

def loose_files(folder, now):
    """List the files directly inside a folder, skipping hidden and very recent ones."""
    hidden = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM
    files = []
    for entry in os.scandir(folder):
        try:
            if entry.name.startswith(".") or not entry.is_file(follow_symlinks=False):
                continue
            info = os.lstat(entry.path)  # entry.stat() has no creation time on Windows
        except OSError:
            continue
        age = now - max(info.st_mtime, info.st_ctime)
        if not info.st_file_attributes & hidden and age >= RECENT_SECONDS:
            files.append((Path(entry.path), age))
    return sorted(files)


def same_content(first, second):
    try:
        return second.is_file() and filecmp.cmp(first, second, shallow=False)
    except OSError:
        return False


def is_duplicate(file, target):
    """True only when an identical copy exists elsewhere, never from the name alone."""
    if same_content(file, target / file.name):
        return True
    match = COPY_NAME.fullmatch(file.stem)
    if not match:
        return False
    original = match.group(1) + file.suffix
    return same_content(file, file.with_name(original)) or same_content(file, target / original)


def plan_actions(config, now=None):
    """Return (actions, problems) for the configured folders."""
    now = time.time() if now is None else now
    targets = {
        extension: (category, Path(config["destinations"][category]))
        for category, extensions in EXTENSIONS.items()
        for extension in extensions
    }
    actions, problems = [], []
    for source in map(Path, config["sources"]):
        try:
            files = loose_files(source, now)
        except OSError as error:
            problems.append((source, error))
            continue
        for file, age in files:
            extension = file.suffix.lower()
            if extension in UNFINISHED_DOWNLOADS:
                if age >= ABANDONED_SECONDS:
                    actions.append(Action("unfinished download", file, None))
                continue
            if extension not in targets or file == Path(config["log_file"]):
                continue
            category, target = targets[extension]
            if os.path.normcase(target) == os.path.normcase(source):
                continue
            if is_duplicate(file, target):
                actions.append(Action("duplicate", file, None))
            else:
                actions.append(Action(category, file, target))
    return actions, problems


# --------------------------------------------------------------------------
# Doing it
# --------------------------------------------------------------------------

def free_path(target, name):
    """Never overwrite: "photo.jpg" becomes "photo (1).jpg" when the name is taken."""
    candidate = target / name
    number = 1
    while candidate.exists():
        candidate = target / f"{Path(name).stem} ({number}){Path(name).suffix}"
        number += 1
    return candidate


def simplify_error(error):
    code = getattr(error, "winerror", None)
    if code in (32, 33):
        return "The file is being used by another program."
    if isinstance(error, PermissionError):
        return "The bot does not have permission to access this file or folder."
    if isinstance(error, FileNotFoundError):
        return "The file or folder no longer exists."
    if code in (39, 112):
        return "The destination drive is full."
    return f"Unexpected problem: {error}"


def write_log(log_file, new_entries):
    log_file = Path(log_file)
    entries = []
    if log_file.exists():
        try:
            entries = json.loads(log_file.read_text(encoding="utf-8"))
            if not isinstance(entries, list):
                raise ValueError("not a list")
        except ValueError:
            # Keep a damaged log aside instead of deleting it
            entries = []
            log_file.replace(free_path(log_file.parent, "bot_log_damaged.json"))
    log_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = log_file.with_suffix(".tmp")
    content = json.dumps((entries + new_entries)[-LOG_LIMIT:], indent=4, ensure_ascii=False)
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(log_file)


def organize(config):
    """Sort the files. Return (number of files handled, number of errors)."""
    from send2trash import send2trash

    actions, problems = plan_actions(config)
    date = datetime.now().isoformat(timespec="seconds")
    entries = [
        {"date": date, "action": "error", "file": "", "from": str(folder), "error": simplify_error(error)}
        for folder, error in problems
    ]
    done = 0
    for action in actions:
        entry = {"date": date, "action": "", "file": action.file.name, "from": str(action.file.parent)}
        try:
            if action.target is None:
                send2trash(str(action.file))
                entry["action"] = f"recycle bin ({action.label})"
            else:
                action.target.mkdir(parents=True, exist_ok=True)
                destination = free_path(action.target, action.file.name)
                shutil.move(str(action.file), str(destination))
                entry["action"] = f"moved ({action.label})"
                entry["to"] = str(destination)
            done += 1
        except Exception as error:
            entry["action"] = "error"
            entry["error"] = simplify_error(error)
        entries.append(entry)

    errors = sum(entry["action"] == "error" for entry in entries)
    if entries:
        try:
            write_log(config["log_file"], entries)
        except OSError:
            errors += 1
    return done, errors


# --------------------------------------------------------------------------
# Guided setup
# --------------------------------------------------------------------------

def ask_yes_no(question):
    while True:
        answer = input(f"{question} [y/n]: ").strip().lower()
        if answer in ("y", "yes", "s", "si", "sì"):
            return True
        if answer in ("n", "no"):
            return False


def print_preview(config):
    actions, problems = plan_actions(config)
    for folder, error in problems:
        print(f"  Cannot read {folder}: {simplify_error(error)}")
    for action in actions[:30]:
        print(f"  {action.file.name}  ->  {action.target or f'Recycle Bin ({action.label})'}")
    if len(actions) > 30:
        print(f"  ...and {len(actions) - 30} more")
    if not actions:
        print("  Nothing to sort right now.")


def run_setup():
    config = default_config()
    print("=" * 62)
    print(" SNIFFER BOT - FIRST SETUP")
    print("=" * 62)
    print("The bot sorts loose files by type. Subfolders are never touched")
    print("and existing files are never overwritten.\n")
    print("Files will go to:")
    for category, folder in config["destinations"].items():
        print(f"  {category:<10} {folder}")

    print(f"\nFolder to tidy up: {config['sources'][0]}")
    if ask_yes_no(f"Also tidy up your user folder ({Path.home()})?"):
        config["sources"].append(str(Path.home()))
    while True:
        extra = input("Another folder to tidy up (paste its path, or press Enter to continue): ").strip().strip('"')
        if not extra:
            break
        folder = Path(extra)
        if not folder.is_absolute() or not folder.is_dir():
            print("That folder does not exist. Paste the full path, for example D:\\Files")
        elif os.path.normcase(folder) in map(os.path.normcase, config["sources"]):
            print("That folder is already in the list.")
        else:
            config["sources"].append(str(folder))
            print("Added.")

    print("\nPREVIEW - nothing has been moved yet:")
    print_preview(config)
    if not ask_yes_no("\nSave these settings and sort the files now?"):
        print("Setup cancelled. Nothing was saved or moved.")
        return None

    save_config(config)
    autostart = ask_yes_no("Run the bot every time you sign in to Windows?")
    set_autostart(autostart)
    if autostart:
        print("Keep this folder where it is, or automatic startup will stop working.")
    return config


def show_result(done, errors):
    if errors:
        title = "Finished with some errors"
        message = f"Files sorted: {done}. Errors: {errors}. Details are in {LOG_NAME}, in Documents."
    else:
        title = "All done"
        message = f"Files sorted: {done}. No errors."
    if sys.stdout is not None:
        print(f"\n{title}. {message}")
    if done or errors:
        try:
            from winotify import Notification
            Notification(app_id=APP_NAME, title=title, msg=message).show()
        except Exception:
            pass  # the files are sorted even when the notification fails


def main():
    parser = argparse.ArgumentParser(description="Sort loose files into the right Windows folders.")
    parser.add_argument("--setup", action="store_true", help="run the guided setup again")
    parser.add_argument("--preview", action="store_true", help="show what would happen, change nothing")
    parser.add_argument("--reset", action="store_true", help="delete settings and automatic startup")
    options = parser.parse_args()

    if options.reset:
        set_autostart(False)
        CONFIG_FILE.unlink(missing_ok=True)
        print("Settings deleted and automatic startup disabled. Your files were not touched.")
        return 0

    config = load_config()
    if options.preview:
        print_preview(config or default_config())
        return 0
    if options.setup or config is None:
        if sys.stdin is None:
            ctypes.windll.user32.MessageBoxW(
                None, "The bot is not set up yet. Open start.bat to begin.", APP_NAME, 0x30)
            return 1
        config = run_setup()
        if config is None:
            return 1

    done, errors = organize(config)
    show_result(done, errors)
    return 1 if errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
        sys.exit(1)
