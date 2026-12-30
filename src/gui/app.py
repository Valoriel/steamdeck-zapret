"""PySide6 application bootstrap."""

from __future__ import annotations

import os
import sys

from PySide6.QtWidgets import QApplication

from .main_window import MainWindow


def main() -> int:
    if os.name != "posix":
        os.environ.setdefault("STEAMDECK_ZAPRET_MOCK", "1")
    app = QApplication(sys.argv)
    app.setApplicationName("Steam Deck Zapret")
    window = MainWindow()
    window.show()
    return app.exec()
