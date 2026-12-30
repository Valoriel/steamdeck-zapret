"""Invoke the backend CLI from the GUI."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


class BackendError(RuntimeError):
    pass


PRIVILEGED = {"start", "stop", "restart", "autostart", "apply-hosts"}


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def backend_command() -> list[str]:
    env_home = os.environ.get("STEAMDECK_ZAPRET_HOME")
    cmd = [sys.executable, "-m", "backend"]
    if env_home:
        cmd.extend(["--home", env_home])
    return cmd


def helper_command() -> list[str] | None:
    home = Path(os.environ.get("STEAMDECK_ZAPRET_HOME", Path.home() / ".local/share/steamdeck-zapret"))
    candidates = [
        Path.home() / ".local/bin/steamdeck-zapret-helper",
        home / "helper" / "zapret-helper",
        project_root() / "helper" / "zapret-helper",
    ]
    for path in candidates:
        if path.exists():
            if shutil.which("pkexec"):
                return ["pkexec", str(path)]
            if shutil.which("sudo"):
                return ["sudo", str(path)]
            return [str(path)]
    return None


def run_backend(*args: str, timeout: int = 120) -> Any:
    env = os.environ.copy()
    src = str(project_root() / "src")
    env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
    linux = os.name == "posix"
    mock = env.get("STEAMDECK_ZAPRET_MOCK", "").strip() in {"1", "true", "yes"} or not linux
    if mock:
        env.setdefault("STEAMDECK_ZAPRET_MOCK", "1")

    cmd: list[str]
    if linux and not mock and args and args[0] in PRIVILEGED:
        helper = helper_command()
        if not helper:
            raise BackendError("не найден privileged helper")
        action = args[0]
        if action == "autostart":
            action = "enable" if args[1] == "on" else "disable"
        elif action == "apply-hosts":
            # hosts update still goes through backend, but needs root
            cmd = ["pkexec" if shutil.which("pkexec") else "sudo", *backend_command(), *args]
            helper = None
        elif action == "update-ipset":
            cmd = [*backend_command(), *args]
            helper = None
        if helper:
            cmd = [*helper, action]
    else:
        cmd = [*backend_command(), *args]

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
        cwd=str(project_root()),
    )
    if proc.returncode != 0:
        raise BackendError(proc.stderr.strip() or proc.stdout.strip() or "ошибка backend")
    text = proc.stdout.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text
