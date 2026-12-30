"""Collect diagnostic information for the GUI."""

from __future__ import annotations

import os
from pathlib import Path

from .paths import Paths
from .runtime import is_linux, is_mock, run, which
from .service import ZapretService


def _read_os_release() -> str:
    path = Path("/etc/os-release")
    if not path.exists():
        return os.name
    data = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            data[key] = value.strip().strip('"')
    return data.get("PRETTY_NAME") or data.get("NAME") or "Linux"


def collect_diagnostics(paths: Paths | None = None) -> list[dict[str, str]]:
    paths = paths or Paths()
    service = ZapretService(paths)
    status = service.status()
    rows = [
        {"name": "Система", "value": _read_os_release(), "ok": "yes"},
        {"name": "Режим", "value": "mock" if status["mock"] else "live", "ok": "yes"},
        {"name": "Стратегия", "value": status["strategy"], "ok": "yes"},
        {
            "name": "Служба",
            "value": "запущена" if status["running"] else "остановлена",
            "ok": "yes" if status["running"] else "no",
        },
        {
            "name": "nfqws2",
            "value": status["nfqws2"] if status["nfqws2_present"] else "не найден",
            "ok": "yes" if status["nfqws2_present"] or status["mock"] else "no",
        },
        {
            "name": "nft",
            "value": "найден" if which("nft") else "не найден",
            "ok": "yes" if which("nft") or status["mock"] else "no",
        },
        {
            "name": "Служба systemd",
            "value": "установлена" if status["service_installed"] else "не установлена",
            "ok": "yes" if status["service_installed"] else "no",
        },
    ]

    if is_linux() and not is_mock():
        module = Path("/sys/module/nft_queue")
        rows.append(
            {
                "name": "Модуль nft_queue",
                "value": "загружен" if module.exists() else "не загружен",
                "ok": "yes" if module.exists() else "no",
            }
        )
        nft = run(["nft", "list", "table", "inet", "steamdeck_zapret"]) if which("nft") else None
        rows.append(
            {
                "name": "Таблица nftables",
                "value": "есть" if nft and nft.returncode == 0 else "нет",
                "ok": "yes" if nft and nft.returncode == 0 else "no",
            }
        )
    return rows
