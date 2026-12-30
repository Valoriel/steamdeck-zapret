"""Download list updates and check upstream versions."""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

from .constants import (
    FLOWSEAL_HOSTS_URL,
    FLOWSEAL_IPSET_URL,
    FLOWSEAL_VERSION,
    FLOWSEAL_VERSION_URL,
    ZAPRET2_VERSION,
)
from .lists import apply_ipset_mode_files, lists_dir
from .paths import Paths


def fetch_text(url: str, timeout: int = 20) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "steamdeck-zapret"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "steamdeck-zapret"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_updates() -> dict[str, str]:
    flowseal = FLOWSEAL_VERSION
    try:
        flowseal = fetch_text(FLOWSEAL_VERSION_URL).strip() or FLOWSEAL_VERSION
    except OSError:
        pass
    return {
        "local_flowseal": FLOWSEAL_VERSION,
        "remote_flowseal": flowseal,
        "local_zapret2": ZAPRET2_VERSION,
        "flowseal_update": "yes" if flowseal != FLOWSEAL_VERSION else "no",
    }


def update_ipset(paths: Paths | None = None) -> Path:
    paths = paths or Paths()
    text = fetch_text(FLOWSEAL_IPSET_URL)
    dest_dir = lists_dir(paths)
    backup = dest_dir / "ipset-all.txt.backup"
    backup.write_text(text, encoding="utf-8")
    apply_ipset_mode_files(paths, "loaded")
    return dest_dir / "ipset-all.txt"


def update_hosts_preview(paths: Paths | None = None) -> str:
    paths = paths or Paths()
    try:
        return fetch_text(FLOWSEAL_HOSTS_URL)
    except OSError:
        local = paths.service_data / "hosts"
        return local.read_text(encoding="utf-8") if local.exists() else ""


def apply_hosts(content: str, hosts_path: Path | None = None) -> Path:
    target = hosts_path or Path("/etc/hosts")
    current = target.read_text(encoding="utf-8", errors="replace") if target.exists() else ""
    marker = "# BEGIN steamdeck-zapret"
    end = "# END steamdeck-zapret"
    block = f"{marker}\n{content.strip()}\n{end}\n"
    if marker in current and end in current:
        before = current.split(marker, 1)[0]
        after = current.split(end, 1)[1]
        new = before.rstrip() + "\n\n" + block + after.lstrip()
    else:
        new = current.rstrip() + "\n\n" + block
    target.write_text(new, encoding="utf-8")
    return target
