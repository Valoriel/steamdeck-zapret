"""Persistent application settings."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .constants import DEFAULT_CONFIG, GAME_MODES, IPSET_MODES, YOUTUBE_WS_MODES
from .paths import Paths


class ConfigError(ValueError):
    pass


def _validate_ports(value: str) -> str:
    text = (value or "").strip().replace(" ", "")
    if not text:
        raise ConfigError("пустой диапазон портов")
    for part in text.split(","):
        if "-" in part:
            start, end = part.split("-", 1)
            if not (start.isdigit() and end.isdigit()):
                raise ConfigError(f"некорректный диапазон портов: {part}")
            if not (1 <= int(start) <= int(end) <= 65535):
                raise ConfigError(f"порты вне диапазона: {part}")
        elif part.isdigit():
            if not (1 <= int(part) <= 65535):
                raise ConfigError(f"порт вне диапазона: {part}")
        else:
            raise ConfigError(f"некорректный порт: {part}")
    return text


class ConfigStore:
    def __init__(self, paths: Paths | None = None) -> None:
        self.paths = paths or Paths()

    def load(self) -> dict[str, Any]:
        data = deepcopy(DEFAULT_CONFIG)
        path = self.paths.config_file
        if path.exists():
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        return self._normalize(data)

    def save(self, data: dict[str, Any]) -> dict[str, Any]:
        normalized = self._normalize(data)
        self.paths.ensure_runtime_dirs()
        self.paths.config_file.write_text(
            json.dumps(normalized, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return normalized

    def update(self, **changes: Any) -> dict[str, Any]:
        data = self.load()
        data.update(changes)
        return self.save(data)

    def _normalize(self, data: dict[str, Any]) -> dict[str, Any]:
        result = deepcopy(DEFAULT_CONFIG)
        result.update(data)
        if result["game_filter_mode"] not in GAME_MODES:
            raise ConfigError("неизвестный режим Game Filter")
        if result["ipset_mode"] not in IPSET_MODES:
            raise ConfigError("неизвестный режим IPSet")
        if result["youtube_ws_mode"] not in YOUTUBE_WS_MODES:
            raise ConfigError("неизвестный режим YouTube WS")
        result["game_filter_tcp"] = _validate_ports(str(result["game_filter_tcp"]))
        result["game_filter_udp"] = _validate_ports(str(result["game_filter_udp"]))
        result["autostart"] = bool(result["autostart"])
        result["check_updates"] = bool(result["check_updates"])
        result["strategy"] = str(result["strategy"])
        return result


def game_ports(config: dict[str, Any]) -> tuple[str, str]:
    mode = config["game_filter_mode"]
    tcp = config["game_filter_tcp"]
    udp = config["game_filter_udp"]
    if mode == "all":
        return tcp, udp
    if mode == "tcp":
        return tcp, "12"
    if mode == "udp":
        return "12", udp
    return "12", "12"
