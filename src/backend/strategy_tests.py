"""Test connectivity against Flowseal targets, with optional strategy cycling."""

from __future__ import annotations

import json
import socket
import ssl
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse

from .paths import Paths
from .service import ZapretService
from .strategies import list_strategies


def load_targets(paths: Paths) -> list[tuple[str, str]]:
    path = paths.service_data / "targets.txt"
    targets: list[tuple[str, str]] = []
    if not path.exists():
        return targets
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        targets.append((key.strip(), value.strip().strip('"')))
    return targets


def check_target(value: str, timeout: float = 5.0) -> dict[str, Any]:
    started = time.time()
    try:
        if value.startswith("PING:"):
            host = value.split(":", 1)[1]
            socket.create_connection((host, 443), timeout=timeout).close()
            ok = True
            detail = "tcp/443"
        else:
            parsed = urlparse(value)
            host = parsed.hostname or ""
            context = ssl.create_default_context()
            with socket.create_connection((host, 443), timeout=timeout) as sock:
                with context.wrap_socket(sock, server_hostname=host):
                    pass
            request = urllib.request.Request(value, method="GET", headers={"User-Agent": "steamdeck-zapret"})
            with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
                ok = 200 <= response.status < 500
                detail = f"HTTP {response.status}"
    except (OSError, ssl.SSLError, urllib.error.URLError, TimeoutError) as exc:
        ok = False
        detail = str(exc)
    return {"ok": ok, "detail": detail, "ms": int((time.time() - started) * 1000)}


def run_target_tests(paths: Paths | None = None) -> dict[str, Any]:
    paths = paths or Paths()
    results = []
    passed = 0
    for name, value in load_targets(paths):
        item = check_target(value)
        item["name"] = name
        item["target"] = value
        results.append(item)
        if item["ok"]:
            passed += 1
    return {"passed": passed, "total": len(results), "results": results}


def run_strategy_tests(paths: Paths | None = None, strategies: list[str] | None = None) -> dict[str, Any]:
    paths = paths or Paths()
    service = ZapretService(paths)
    names = strategies or list_strategies(paths)
    report: dict[str, Any] = {"strategies": {}, "best": None}
    best_score = -1
    original = service.config_store.load()["strategy"]
    was_running = service.is_running()

    try:
        for name in names:
            service.apply_settings(strategy=name)
            if not service.is_running():
                service.start()
            time.sleep(0.4)
            result = run_target_tests(paths)
            report["strategies"][name] = result
            if result["passed"] > best_score:
                best_score = result["passed"]
                report["best"] = name
    finally:
        service.apply_settings(strategy=report["best"] or original)
        if not was_running:
            service.stop()

    paths.ensure_runtime_dirs()
    paths.results_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
