"""Copy bundled data into the writable home directory."""

from __future__ import annotations

import shutil

from .paths import Paths


def sync_bundled_data(paths: Paths) -> None:
    paths.ensure_runtime_dirs()
    source = paths.bundled / "data"
    dest = paths.home / "data"
    dest.mkdir(parents=True, exist_ok=True)
    if not source.exists() or source.resolve() == dest.resolve():
        return
    for folder in ("lua", "bin", "strategies", "service"):
        src = source / folder
        dst = dest / folder
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)
    lists_src = source / "lists"
    lists_dst = dest / "lists"
    lists_dst.mkdir(parents=True, exist_ok=True)
    if lists_src.exists():
        for item in lists_src.iterdir():
            target = lists_dst / item.name
            if item.is_file() and not target.exists():
                shutil.copy2(item, target)
