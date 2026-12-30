"""Process, privilege and mock helpers."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .paths import Paths


def is_mock() -> bool:
    return os.environ.get("STEAMDECK_ZAPRET_MOCK", "").strip() in {"1", "true", "yes"}


def is_linux() -> bool:
    return os.name == "posix"


def which(name: str) -> str | None:
    return shutil.which(name)


def run(cmd: list[str], check: bool = False, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        check=check,
        timeout=timeout,
        text=True,
        capture_output=True,
    )


def load_mock_state(paths: Paths) -> dict[str, Any]:
    paths.ensure_runtime_dirs()
    if paths.mock_state.exists():
        return json.loads(paths.mock_state.read_text(encoding="utf-8"))
    state = {"running": False, "autostart": False, "nft": False}
    save_mock_state(paths, state)
    return state


def save_mock_state(paths: Paths, state: dict[str, Any]) -> None:
    paths.ensure_runtime_dirs()
    paths.mock_state.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def pid_running(pid_file: Path) -> bool:
    if not pid_file.exists():
        return False
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except ValueError:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True
