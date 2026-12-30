"""Load converted Flowseal strategies."""

from __future__ import annotations

from pathlib import Path

from .paths import Paths


class StrategyError(FileNotFoundError):
    pass


def list_strategies(paths: Paths | None = None) -> list[str]:
    paths = paths or Paths()
    index = paths.strategies / "index.txt"
    if index.exists():
        names = [line.strip() for line in index.read_text(encoding="utf-8").splitlines() if line.strip()]
        if names:
            return names
    files = sorted(paths.strategies.glob("*.args"), key=lambda p: p.name.lower())
    return [path.stem for path in files]


def strategy_path(name: str, paths: Paths | None = None) -> Path:
    paths = paths or Paths()
    path = paths.strategies / f"{name}.args"
    if not path.exists():
        raise StrategyError(f"стратегия не найдена: {name}")
    return path


def load_strategy_tokens(name: str, paths: Paths | None = None) -> list[str]:
    path = strategy_path(name, paths)
    tokens = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not tokens:
        raise StrategyError(f"пустая стратегия: {name}")
    return tokens
