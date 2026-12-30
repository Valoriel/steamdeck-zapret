"""CLI entry point used by the GUI, installer and systemd helper."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running as `python -m backend` from src/ or as a script.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from backend.command import build_nfqws_args
    from backend.config import ConfigStore
    from backend.diagnostics import collect_diagnostics
    from backend.fakes import list_fakes, replace_active_fake
    from backend.lists import lists_dir, read_list, write_list
    from backend.paths import Paths
    from backend.service import ServiceError, ZapretService
    from backend.strategies import list_strategies
    from backend.strategy_tests import run_strategy_tests, run_target_tests
    from backend.updates import apply_hosts, check_updates, update_hosts_preview, update_ipset
else:
    from .command import build_nfqws_args
    from .config import ConfigStore
    from .diagnostics import collect_diagnostics
    from .fakes import list_fakes, replace_active_fake
    from .lists import lists_dir, read_list, write_list
    from .paths import Paths
    from .service import ServiceError, ZapretService
    from .strategies import list_strategies
    from .strategy_tests import run_strategy_tests, run_target_tests
    from .updates import apply_hosts, check_updates, update_hosts_preview, update_ipset


def _print(data) -> None:
    if isinstance(data, (dict, list)):
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="steamdeck-zapret")
    parser.add_argument("--home", type=Path, default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status")
    sub.add_parser("start")
    sub.add_parser("stop")
    sub.add_parser("restart")
    sub.add_parser("strategies")
    sub.add_parser("diagnostics")
    sub.add_parser("targets")
    sub.add_parser("test-strategies")
    sub.add_parser("check-updates")
    sub.add_parser("update-ipset")
    sub.add_parser("hosts-preview")
    sub.add_parser("fakes")
    sub.add_parser("build-args")
    sub.add_parser("nft")
    sub.add_parser("prepare-runtime")

    p_auto = sub.add_parser("autostart")
    p_auto.add_argument("value", choices=("on", "off"))

    p_set = sub.add_parser("set")
    p_set.add_argument("key")
    p_set.add_argument("value")

    p_list_get = sub.add_parser("list-get")
    p_list_get.add_argument("name")
    p_list_set = sub.add_parser("list-set")
    p_list_set.add_argument("name")
    p_list_set.add_argument("file", type=Path)

    p_fake = sub.add_parser("replace-fake")
    p_fake.add_argument("active")
    p_fake.add_argument("source")

    p_hosts = sub.add_parser("apply-hosts")
    p_hosts.add_argument("--path", type=Path, default=None)

    args = parser.parse_args(argv)
    paths = Paths(home=args.home)
    service = ZapretService(paths)

    try:
        if args.cmd == "status":
            _print(service.status())
        elif args.cmd == "start":
            _print(service.start())
        elif args.cmd == "stop":
            _print(service.stop())
        elif args.cmd == "restart":
            _print(service.restart())
        elif args.cmd == "strategies":
            service.prepare()
            _print(list_strategies(paths))
        elif args.cmd == "autostart":
            _print(service.set_autostart(args.value == "on"))
        elif args.cmd == "set":
            value: object = args.value
            if args.key in {"autostart", "check_updates"}:
                value = args.value.lower() in {"1", "true", "on", "yes"}
            _print(service.apply_settings(**{args.key: value}))
        elif args.cmd == "diagnostics":
            _print(collect_diagnostics(paths))
        elif args.cmd == "targets":
            service.prepare()
            _print(run_target_tests(paths))
        elif args.cmd == "test-strategies":
            _print(run_strategy_tests(paths))
        elif args.cmd == "check-updates":
            _print(check_updates())
        elif args.cmd == "update-ipset":
            service.prepare()
            path = update_ipset(paths)
            service.config_store.update(ipset_mode="loaded")
            _print({"updated": str(path)})
        elif args.cmd == "hosts-preview":
            print(update_hosts_preview(paths))
        elif args.cmd == "apply-hosts":
            content = update_hosts_preview(paths)
            target = apply_hosts(content, args.path)
            _print({"updated": str(target)})
        elif args.cmd == "fakes":
            service.prepare()
            _print(list_fakes(paths))
        elif args.cmd == "replace-fake":
            service.prepare()
            dest = replace_active_fake(paths, args.active, args.source)
            _print({"updated": str(dest)})
        elif args.cmd == "list-get":
            service.prepare()
            print(read_list(paths, args.name), end="")
        elif args.cmd == "list-set":
            service.prepare()
            write_list(paths, args.name, args.file.read_text(encoding="utf-8"))
            _print({"updated": args.name, "dir": str(lists_dir(paths))})
        elif args.cmd == "build-args":
            config = service.prepare()
            _print(build_nfqws_args(config, paths))
        elif args.cmd == "nft":
            from backend.nftables import render_nftables

            config = service.prepare()
            print(render_nftables(config), end="")
        elif args.cmd == "prepare-runtime":
            from backend.command import write_args_file
            from backend.nftables import render_nftables

            config = service.prepare()
            built = build_nfqws_args(config, paths, daemon=False)
            write_args_file(built, paths)
            paths.nft_file.write_text(render_nftables(config), encoding="utf-8")
            _print({"args": str(paths.args_file), "nft": str(paths.nft_file)})
        else:
            parser.error("unknown command")
    except (ServiceError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
