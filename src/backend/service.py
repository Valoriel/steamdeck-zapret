"""Start, stop and inspect the zapret service."""

from __future__ import annotations

import os
import signal
from typing import Any

from .command import build_nfqws_args, write_args_file
from .config import ConfigStore
from .constants import SERVICE_NAME
from .lists import apply_ipset_mode_files, detect_ipset_mode, ensure_user_lists
from .nftables import delete_table_command, render_nftables
from .paths import Paths
from .runtime import is_linux, is_mock, load_mock_state, pid_running, run, save_mock_state, which
from .strategies import list_strategies
from .sync import sync_bundled_data


class ServiceError(RuntimeError):
    pass


class ZapretService:
    def __init__(self, paths: Paths | None = None) -> None:
        self.paths = paths or Paths()
        self.config_store = ConfigStore(self.paths)

    def prepare(self) -> dict[str, Any]:
        self.paths.ensure_runtime_dirs()
        sync_bundled_data(self.paths)
        ensure_user_lists(self.paths)
        config = self.config_store.load()
        apply_ipset_mode_files(self.paths, config["ipset_mode"])
        names = list_strategies(self.paths)
        if config["strategy"] not in names and names:
            config = self.config_store.update(strategy=names[0] if "general" not in names else "general")
        return config

    def status(self) -> dict[str, Any]:
        config = self.prepare()
        running = self.is_running()
        return {
            "running": running,
            "autostart": self.is_autostart_enabled(),
            "strategy": config["strategy"],
            "game_filter_mode": config["game_filter_mode"],
            "ipset_mode": detect_ipset_mode(self.paths),
            "youtube_ws_mode": config["youtube_ws_mode"],
            "nfqws2": str(self.paths.nfqws2),
            "nfqws2_present": self.paths.nfqws2.exists(),
            "service_installed": self.is_service_installed(),
            "mock": is_mock() or not is_linux(),
        }

    def is_running(self) -> bool:
        if is_mock() or not is_linux():
            return bool(load_mock_state(self.paths).get("running"))
        if which("systemctl") and self.is_service_installed():
            result = run(["systemctl", "is-active", SERVICE_NAME])
            if result.returncode == 0:
                return True
        return pid_running(self.paths.pid_file)

    def is_service_installed(self) -> bool:
        if is_mock() or not is_linux():
            return True
        return os.path.exists(f"/etc/systemd/system/{SERVICE_NAME}.service")

    def is_autostart_enabled(self) -> bool:
        if is_mock() or not is_linux():
            return bool(load_mock_state(self.paths).get("autostart"))
        if not which("systemctl"):
            return False
        result = run(["systemctl", "is-enabled", SERVICE_NAME])
        return result.returncode == 0

    def start(self) -> dict[str, Any]:
        config = self.prepare()
        args = build_nfqws_args(config, self.paths, daemon=False)
        write_args_file(args, self.paths)
        nft = render_nftables(config)
        self.paths.nft_file.write_text(nft, encoding="utf-8")

        if is_mock() or not is_linux():
            state = load_mock_state(self.paths)
            state["running"] = True
            state["nft"] = True
            save_mock_state(self.paths, state)
            return self.status()

        self._require_root_tools()
        self._apply_nft(nft)
        if self.is_service_installed() and which("systemctl"):
            result = run(["systemctl", "start", SERVICE_NAME])
            if result.returncode != 0:
                raise ServiceError(result.stderr.strip() or "не удалось запустить службу")
        else:
            self._start_process(args)
        return self.status()

    def stop(self) -> dict[str, Any]:
        if is_mock() or not is_linux():
            state = load_mock_state(self.paths)
            state["running"] = False
            state["nft"] = False
            save_mock_state(self.paths, state)
            return self.status()

        if self.is_service_installed() and which("systemctl"):
            run(["systemctl", "stop", SERVICE_NAME])
        self._stop_process()
        self._clear_nft()
        return self.status()

    def restart(self) -> dict[str, Any]:
        self.stop()
        return self.start()

    def set_autostart(self, enabled: bool) -> dict[str, Any]:
        self.config_store.update(autostart=enabled)
        if is_mock() or not is_linux():
            state = load_mock_state(self.paths)
            state["autostart"] = enabled
            save_mock_state(self.paths, state)
            return self.status()
        if not which("systemctl"):
            raise ServiceError("systemctl не найден")
        action = "enable" if enabled else "disable"
        result = run(["systemctl", action, SERVICE_NAME])
        if result.returncode != 0:
            raise ServiceError(result.stderr.strip() or "не удалось изменить автозапуск")
        return self.status()

    def apply_settings(self, **changes: Any) -> dict[str, Any]:
        was_running = self.is_running()
        config = self.config_store.update(**changes)
        apply_ipset_mode_files(self.paths, config["ipset_mode"])
        if was_running:
            return self.restart()
        return self.status()

    def _require_root_tools(self) -> None:
        if not self.paths.nfqws2.exists():
            raise ServiceError(f"не найден nfqws2: {self.paths.nfqws2}")
        if not which("nft"):
            raise ServiceError("не найден nftables (nft)")

    def _apply_nft(self, rules: str) -> None:
        self._clear_nft()
        result = run(["nft", "-f", str(self.paths.nft_file)])
        if result.returncode != 0:
            raise ServiceError(result.stderr.strip() or "не удалось применить nftables")

    def _clear_nft(self) -> None:
        if which("nft"):
            run(delete_table_command())

    def _start_process(self, args: list[str]) -> None:
        self._stop_process()
        log = self.paths.log_file.open("ab")
        proc = __import__("subprocess").Popen(
            [str(self.paths.nfqws2), *args],
            stdout=log,
            stderr=log,
            cwd=str(self.paths.home),
        )
        self.paths.pid_file.write_text(str(proc.pid), encoding="utf-8")

    def _stop_process(self) -> None:
        if not self.paths.pid_file.exists():
            return
        try:
            pid = int(self.paths.pid_file.read_text(encoding="utf-8").strip())
            os.kill(pid, signal.SIGTERM)
        except (ValueError, OSError):
            pass
        self.paths.pid_file.unlink(missing_ok=True)
