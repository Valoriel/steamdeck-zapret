from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from convert_strategies import convert_bat_text, convert_directory  # noqa: E402


SAMPLE = r'''
@echo off
start "zapret" /min "%BIN%winws2.exe" --wf-tcp-out=80,443,%GameFilterTCP% --wf-udp-out=443,%GameFilterUDP% %YoutubeWSOptions% ^
--lua-init=@"%LUA%blobs.lua" ^
%YoutubeWSProfile% ^
--name="Domain Quic" ^
--hostlist="%LISTS%list-general.txt" ^
--lua-desync=fake:blob=quic_google:repeats=6
'''


class ConvertTests(unittest.TestCase):
    def test_sample_conversion(self) -> None:
        tokens = convert_bat_text(SAMPLE)
        self.assertNotIn("--wf-tcp-out=80,443,{GAME_TCP}", tokens)
        self.assertIn("{YOUTUBE_WS_OPTIONS}", tokens)
        self.assertIn("{YOUTUBE_WS_PROFILE}", tokens)
        self.assertIn("--lua-init=@{LUA}/blobs.lua", tokens)
        self.assertIn("--hostlist={LISTS}/list-general.txt", tokens)
        self.assertTrue(all(not item.startswith("--wf-") for item in tokens))

    def test_repo_strategies(self) -> None:
        strategies = ROOT / "data" / "strategies"
        names = [line.strip() for line in (strategies / "index.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(names), 24)
        self.assertIn("general", names)
        self.assertIn("general (ALT14)", names)
        self.assertIn("general (FAKE TLS AUTO ALT4)", names)
        self.assertIn("general (EXP)", names)
        for name in names:
            text = (strategies / f"{name}.args").read_text(encoding="utf-8")
            self.assertNotIn("winws2", text)
            self.assertNotIn("--wf-", text)
            self.assertIn("{LISTS}/", text)
            self.assertIn("--lua-desync=", text)


class ConvertDirectoryTests(unittest.TestCase):
    def test_missing_source(self) -> None:
        with self.assertRaises(FileNotFoundError):
            convert_directory(ROOT / "missing-flowseal", ROOT / "tmp-out")


if __name__ == "__main__":
    unittest.main()
