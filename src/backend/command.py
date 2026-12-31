"""Build nfqws2 command line from a strategy and current settings."""

from __future__ import annotations

import os
from typing import Any

from .config import game_ports
from .constants import BASE_TCP_PORTS, BASE_UDP_PORTS, DESYNC_MARK, QNUM
from .lists import lists_dir
from .paths import Paths
from .strategies import load_strategy_tokens
from .youtube_ws import youtube_ws_parts


def expand_token(token: str, mapping: dict[str, str]) -> list[str]:
    if token == "{YOUTUBE_WS_OPTIONS}":
        return mapping["youtube_options"].split() if mapping["youtube_options"] else []
    if token == "{YOUTUBE_WS_PROFILE}":
        return mapping["youtube_profile"].split() if mapping["youtube_profile"] else []
    result = token
    for key, value in mapping.items():
        result = result.replace("{" + key + "}", value)
    return [result] if result else []


def drop_user(paths: Paths) -> str | None:
    if os.name != "posix":
        return None
    try:
        import pwd

        home = paths.home if paths.home.exists() else paths.data
        return pwd.getpwuid(home.stat().st_uid).pw_name
    except Exception:
        return None


def intercept_ports(config: dict[str, Any]) -> tuple[str, str]:
    game_tcp, game_udp = game_ports(config)
    tcp = BASE_TCP_PORTS if game_tcp == "12" else f"{BASE_TCP_PORTS},{game_tcp}"
    udp = BASE_UDP_PORTS if game_udp == "12" else f"{BASE_UDP_PORTS},{game_udp}"
    return tcp, udp


def build_nfqws_args(
    config: dict[str, Any],
    paths: Paths | None = None,
    daemon: bool = False,
) -> list[str]:
    paths = paths or Paths()
    game_tcp, game_udp = game_ports(config)
    youtube_options, youtube_profile = youtube_ws_parts(config["youtube_ws_mode"], paths)
    mapping = {
        "LISTS": lists_dir(paths).as_posix(),
        "LUA": paths.lua.as_posix(),
        "BIN": paths.bin.as_posix(),
        "GAME_TCP": game_tcp,
        "GAME_UDP": game_udp,
        "youtube_options": " ".join(youtube_options),
        "youtube_profile": " ".join(youtube_profile),
    }

    args = [
        f"--qnum={QNUM}",
        f"--fwmark={DESYNC_MARK}",
        f"--chdir={paths.data.as_posix()}",
        f"--pidfile={paths.pid_file.as_posix()}",
    ]
    user = drop_user(paths)
    if user:
        args.append(f"--user={user}")
    if daemon:
        args.append("--daemon")

    for token in load_strategy_tokens(config["strategy"], paths):
        args.extend(expand_token(token, mapping))
    return args


def write_args_file(args: list[str], paths: Paths) -> None:
    paths.ensure_runtime_dirs()
    paths.args_file.write_text("\n".join(args) + "\n", encoding="utf-8")
