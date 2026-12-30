"""Replace active Discord/game fake payloads."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .paths import Paths

ACTIVE_FILES = {
    "ACTIVE_DISCORD": "ACTIVE_DISCORD_UDP.bin",
    "ACTIVE_GAME": "ACTIVE_GAME_UDP.bin",
}


def _bin_dir(paths: Paths) -> Path:
    home_bin = paths.home / "data" / "bin"
    if home_bin.exists():
        return home_bin
    return paths.bin


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def list_fakes(paths: Paths) -> dict[str, list[dict[str, str]]]:
    directory = _bin_dir(paths)
    active = []
    available = []
    if not directory.exists():
        return {"active": active, "available": available}
    for label, filename in ACTIVE_FILES.items():
        path = directory / filename
        if path.exists():
            active.append({"id": label, "file": filename, "sha256": file_sha256(path)})
    for path in sorted(directory.glob("*.bin")):
        if path.name.startswith("ACTIVE_"):
            continue
        available.append({"id": path.stem, "file": path.name, "sha256": file_sha256(path)})
    return {"active": active, "available": available}


def replace_active_fake(paths: Paths, active_id: str, source_file: str) -> Path:
    if active_id not in ACTIVE_FILES:
        raise ValueError("неизвестный active fake")
    directory = _bin_dir(paths)
    source = directory / source_file
    if not source.exists():
        raise FileNotFoundError(source_file)
    dest = directory / ACTIVE_FILES[active_id]
    shutil.copy2(source, dest)
    return dest
