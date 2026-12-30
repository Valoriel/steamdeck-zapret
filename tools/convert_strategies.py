#!/usr/bin/env python3
"""Convert Flowseal general*.bat strategies to nfqws2 argument templates."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WINWS_MARKERS = ("winws2.exe", "winws.exe")
DROP_PREFIXES = ("--wf-tcp-out=", "--wf-udp-out=", "--wf-tcp-empty=")


def strategy_name_from_bat(path: Path) -> str:
    return path.stem


def join_bat_command(text: str) -> str:
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("::") or line.lower().startswith("rem "):
            continue
        if line.endswith("^"):
            line = line[:-1].rstrip()
        lines.append(line)
    return " ".join(lines)


def extract_winws_args(command: str) -> str:
    lower = command.lower()
    idx = -1
    marker_len = 0
    for marker in WINWS_MARKERS:
        found = lower.find(marker)
        if found != -1:
            idx = found
            marker_len = len(marker)
            break
    if idx == -1:
        raise ValueError("winws2.exe not found in bat command")
    rest = command[idx + marker_len :].strip()
    if rest.startswith('"'):
        rest = rest[1:]
    return rest.strip()


def tokenize(args: str) -> list[str]:
    tokens: list[str] = []
    current: list[str] = []
    quote = None
    i = 0
    while i < len(args):
        ch = args[i]
        if quote:
            if ch == quote:
                quote = None
            else:
                current.append(ch)
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            continue
        if ch.isspace():
            if current:
                tokens.append("".join(current))
                current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    if current:
        tokens.append("".join(current))
    return tokens


def rewrite_token(token: str) -> str | None:
    if token.startswith(DROP_PREFIXES):
        return None
    token = token.replace("%GameFilterTCP%", "{GAME_TCP}")
    token = token.replace("%GameFilterUDP%", "{GAME_UDP}")
    token = token.replace("%YoutubeWSOptions%", "{YOUTUBE_WS_OPTIONS}")
    token = token.replace("%YoutubeWSProfile%", "{YOUTUBE_WS_PROFILE}")
    token = token.replace("%LISTS%", "{LISTS}/")
    token = token.replace("%LUA%", "{LUA}/")
    token = token.replace("%BIN%", "{BIN}/")
    token = token.replace("\\", "/")
    token = re.sub(r"/{2,}", "/", token)
    return token


def convert_bat_text(text: str) -> list[str]:
    command = join_bat_command(text)
    raw_args = extract_winws_args(command)
    converted: list[str] = []
    for token in tokenize(raw_args):
        rewritten = rewrite_token(token)
        if rewritten:
            converted.append(rewritten)
    if "{YOUTUBE_WS_PROFILE}" not in converted:
        raise ValueError("converted strategy is missing YouTube WS profile placeholder")
    if not any(item.startswith("--lua-desync=") or item.startswith("--name=") for item in converted):
        raise ValueError("converted strategy has no profiles")
    return converted


def convert_file(src: Path, dest: Path) -> None:
    tokens = convert_bat_text(src.read_text(encoding="utf-8", errors="replace"))
    dest.write_text("\n".join(tokens) + "\n", encoding="utf-8")


def convert_directory(src_dir: Path, dest_dir: Path) -> list[str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    names: list[str] = []
    bats = sorted(
        src_dir.glob("general*.bat"),
        key=lambda p: (p.stem != "general", p.stem.lower()),
    )
    if not bats:
        raise FileNotFoundError(f"no general*.bat files in {src_dir}")
    for bat in bats:
        name = strategy_name_from_bat(bat)
        convert_file(bat, dest_dir / f"{name}.args")
        names.append(name)
    index = dest_dir / "index.txt"
    index.write_text("\n".join(names) + "\n", encoding="utf-8")
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path, help="Flowseal repository directory")
    parser.add_argument("dest", type=Path, help="output strategies directory")
    args = parser.parse_args(argv)
    names = convert_directory(args.src, args.dest)
    print(f"converted {len(names)} strategies")
    for name in names:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
