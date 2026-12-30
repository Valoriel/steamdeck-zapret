from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("PySide6 is not installed")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ["STEAMDECK_ZAPRET_MOCK"] = "1"
        cls._tmp = tempfile.TemporaryDirectory()
        os.environ["STEAMDECK_ZAPRET_HOME"] = cls._tmp.name
        cls.app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_main_window_builds(self) -> None:
        from gui.main_window import MainWindow

        window = MainWindow()
        self.assertEqual(window.windowTitle(), "Steam Deck Zapret")
        self.assertIsNotNone(window.centralWidget())
        window.close()


if __name__ == "__main__":
    unittest.main()
