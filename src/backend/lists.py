"""Hostlists, IP sets and user list files."""

from __future__ import annotations

import shutil
from pathlib import Path

from .constants import DUMMY_IPSET
from .paths import Paths


USER_FILES = {
    "list-general-user.txt": "# Never leave this file empty\ndomain.example.abc\n",
    "list-exclude-user.txt": "domain.example.abc\n",
    "ipset-exclude-user.txt": f"{DUMMY_IPSET}\n",
}


def ensure_user_lists(paths: Paths) -> None:
    paths.ensure_runtime_dirs()
    lists_dir = _writable_lists(paths)
    lists_dir.mkdir(parents=True, exist_ok=True)
    _seed_base_lists(paths, lists_dir)
    for name, content in USER_FILES.items():
        target = lists_dir / name
        if not target.exists():
            target.write_text(content, encoding="utf-8")
    apply_ipset_mode_files(paths, detect_ipset_mode(paths))


def _writable_lists(paths: Paths) -> Path:
    home_lists = paths.home / "data" / "lists"
    if paths.lists.resolve() == home_lists.resolve() or (paths.home / "data").exists():
        home_lists.mkdir(parents=True, exist_ok=True)
        return home_lists
    return paths.lists


def _seed_base_lists(paths: Paths, lists_dir: Path) -> None:
    source = paths.bundled / "data" / "lists"
    if not source.exists():
        source = paths.lists
    for item in source.iterdir():
        dest = lists_dir / item.name
        if item.is_file() and not dest.exists():
            shutil.copy2(item, dest)


def detect_ipset_mode(paths: Paths) -> str:
    path = _writable_lists(paths) / "ipset-all.txt"
    if not path.exists():
        return "none"
    raw = path.read_text(encoding="utf-8", errors="replace")
    if not raw.strip():
        return "any"
    if DUMMY_IPSET in raw:
        return "none"
    return "loaded"


def apply_ipset_mode_files(paths: Paths, mode: str) -> None:
    lists_dir = _writable_lists(paths)
    current = lists_dir / "ipset-all.txt"
    backup = lists_dir / "ipset-all.txt.backup"
    bundled_backup = paths.bundled / "data" / "lists" / "ipset-all.txt.backup"
    service_list = paths.service_data / "ipset-service.txt"

    if mode == "none":
        if current.exists() and detect_ipset_mode(paths) == "loaded":
            shutil.copy2(current, backup)
        current.write_text(f"{DUMMY_IPSET}\n", encoding="utf-8")
        return

    if mode == "any":
        if current.exists() and detect_ipset_mode(paths) == "loaded":
            shutil.copy2(current, backup)
        current.write_text("", encoding="utf-8")
        return

    if backup.exists() and backup.stat().st_size > 0:
        shutil.copy2(backup, current)
        return
    if bundled_backup.exists():
        shutil.copy2(bundled_backup, current)
        shutil.copy2(bundled_backup, backup)
        return
    if service_list.exists():
        shutil.copy2(service_list, current)
        shutil.copy2(service_list, backup)
        return
    raise FileNotFoundError("нет резервной копии ipset-all.txt")


def read_list(paths: Paths, name: str) -> str:
    path = _writable_lists(paths) / name
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def write_list(paths: Paths, name: str, content: str) -> None:
    allowed = {
        "list-general-user.txt",
        "list-exclude-user.txt",
        "ipset-exclude-user.txt",
        "list-general.txt",
        "list-exclude.txt",
        "list-google.txt",
        "ipset-all.txt",
        "ipset-exclude.txt",
    }
    if name not in allowed:
        raise ValueError(f"нельзя изменять файл {name}")
    path = _writable_lists(paths) / name
    path.write_text(content.replace("\r\n", "\n"), encoding="utf-8")


def lists_dir(paths: Paths) -> Path:
    return _writable_lists(paths)
