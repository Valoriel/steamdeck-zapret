"""Resolve install, data and runtime paths."""

from __future__ import annotations

import os
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_home() -> Path:
    override = os.environ.get("STEAMDECK_ZAPRET_HOME")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / "steamdeck-zapret"
    return Path.home() / ".local" / "share" / "steamdeck-zapret"


class Paths:
    def __init__(self, home: Path | None = None, bundled: Path | None = None) -> None:
        self.home = Path(home) if home else default_home()
        self.bundled = Path(bundled) if bundled else repo_root()

    @property
    def data(self) -> Path:
        installed = self.home / "data"
        if installed.exists():
            return installed
        return self.bundled / "data"

    @property
    def lists(self) -> Path:
        return self.data / "lists"

    @property
    def lua(self) -> Path:
        return self.data / "lua"

    @property
    def bin(self) -> Path:
        return self.data / "bin"

    @property
    def strategies(self) -> Path:
        return self.data / "strategies"

    @property
    def service_data(self) -> Path:
        return self.data / "service"

    @property
    def nfqws2(self) -> Path:
        env = os.environ.get("STEAMDECK_ZAPRET_NFQWS2")
        if env:
            return Path(env)
        installed = self.home / "nfqws2"
        if installed.exists():
            return installed
        return self.bundled / "runtime" / "nfqws2"

    @property
    def config_file(self) -> Path:
        return self.home / "config.json"

    @property
    def state_dir(self) -> Path:
        return self.home / "state"

    @property
    def pid_file(self) -> Path:
        return self.state_dir / "nfqws2.pid"

    @property
    def log_file(self) -> Path:
        return self.state_dir / "nfqws2.log"

    @property
    def args_file(self) -> Path:
        return self.state_dir / "nfqws2.args"

    @property
    def nft_file(self) -> Path:
        return self.state_dir / "nftables.nft"

    @property
    def results_file(self) -> Path:
        return self.state_dir / "strategy-results.json"

    @property
    def mock_state(self) -> Path:
        return self.state_dir / "mock-state.json"

    def ensure_runtime_dirs(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        lists = self.home / "data" / "lists"
        lists.mkdir(parents=True, exist_ok=True)
