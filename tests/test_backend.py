from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from backend.command import build_nfqws_args, intercept_ports  # noqa: E402
from backend.config import ConfigError, ConfigStore, game_ports  # noqa: E402
from backend.lists import detect_ipset_mode  # noqa: E402
from backend.nftables import render_nftables  # noqa: E402
from backend.paths import Paths  # noqa: E402
from backend.service import ZapretService  # noqa: E402
from backend.strategies import list_strategies  # noqa: E402
from backend.youtube_ws import youtube_ws_parts  # noqa: E402


class BackendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["STEAMDECK_ZAPRET_HOME"] = str(self.home)
        os.environ["STEAMDECK_ZAPRET_MOCK"] = "1"
        self.paths = Paths(home=self.home, bundled=ROOT)
        self.service = ZapretService(self.paths)
        self.config = self.service.prepare()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_twenty_four_strategies(self) -> None:
        names = list_strategies(self.paths)
        self.assertEqual(len(names), 24)
        self.assertIn("general", names)

    def test_default_game_ports_disabled(self) -> None:
        self.assertEqual(game_ports(self.config), ("12", "12"))
        tcp, udp = intercept_ports(self.config)
        self.assertNotIn("1024-65535", tcp)
        self.assertIn("443", udp)

    def test_game_filter_all_adds_ports(self) -> None:
        config = self.service.config_store.update(game_filter_mode="all")
        tcp, udp = intercept_ports(config)
        self.assertIn("1024-65535", tcp)
        self.assertIn("1024-65535", udp)

    def test_build_args_contains_linux_runtime_flags(self) -> None:
        args = build_nfqws_args(self.config, self.paths)
        joined = " ".join(args)
        self.assertIn("--qnum=200", args)
        if os.name == "posix":
            self.assertTrue(any(item.startswith("--user=") for item in args))
        self.assertIn("--lua-desync=fake:blob=quic_google:repeats=6", args)
        self.assertNotIn("--wf-tcp-out", joined)
        self.assertTrue(any(item.startswith("--hostlist=") for item in args))
        self.assertIn("--name=GooglevideoWS", args)

    def test_youtube_ws_disabled(self) -> None:
        options, profile = youtube_ws_parts("disabled", self.paths)
        self.assertEqual(options, [])
        self.assertEqual(profile, [])
        config = dict(self.config)
        config["youtube_ws_mode"] = "disabled"
        args = build_nfqws_args(config, self.paths)
        self.assertNotIn("--name=GooglevideoWS", args)

    def test_ipset_modes(self) -> None:
        self.assertEqual(detect_ipset_mode(self.paths), "none")
        self.service.apply_settings(ipset_mode="any")
        self.assertEqual(detect_ipset_mode(self.paths), "any")
        self.service.apply_settings(ipset_mode="loaded")
        self.assertEqual(detect_ipset_mode(self.paths), "loaded")
        self.service.apply_settings(ipset_mode="none")
        self.assertEqual(detect_ipset_mode(self.paths), "none")

    def test_nftables_template(self) -> None:
        text = render_nftables(self.config)
        self.assertIn("table inet steamdeck_zapret", text)
        self.assertIn("queue num 200", text)
        self.assertIn("meta mark & 0x40000000", text)

    def test_mock_start_stop(self) -> None:
        status = self.service.start()
        self.assertTrue(status["running"])
        status = self.service.stop()
        self.assertFalse(status["running"])

    def test_invalid_ports(self) -> None:
        with self.assertRaises(ConfigError):
            ConfigStore(self.paths).update(game_filter_tcp="abc")

    def test_config_roundtrip(self) -> None:
        store = ConfigStore(self.paths)
        saved = store.update(strategy="general (ALT)", youtube_ws_mode="ws-fake")
        loaded = store.load()
        self.assertEqual(saved["strategy"], "general (ALT)")
        self.assertEqual(loaded["youtube_ws_mode"], "ws-fake")
        raw = json.loads(self.paths.config_file.read_text(encoding="utf-8"))
        self.assertEqual(raw["strategy"], "general (ALT)")


if __name__ == "__main__":
    unittest.main()
