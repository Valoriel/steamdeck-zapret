"""Main desktop window for Steam Deck Zapret."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .backend_client import BackendError, run_backend

GAME_LABELS = {
    "disabled": "Выключен",
    "tcp": "Только TCP",
    "udp": "Только UDP",
    "all": "TCP и UDP",
}
IPSET_LABELS = {"none": "none", "loaded": "loaded", "any": "any"}
YOUTUBE_LABELS = {
    "disabled": "Выключен",
    "ws-fake": "ws-fake",
    "ws-disorder": "ws-disorder",
    "ws-disorder2": "ws-disorder2",
}


class Worker(QThread):
    ok = Signal(object)
    fail = Signal(str)

    def __init__(self, fn, parent=None) -> None:
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            self.ok.emit(self._fn())
        except Exception as exc:  # noqa: BLE001
            self.fail.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Steam Deck Zapret")
        self.resize(980, 680)
        self._workers: list[Worker] = []

        tabs = QTabWidget()
        tabs.addTab(self._build_home(), "Главная")
        tabs.addTab(self._build_strategies(), "Стратегии")
        tabs.addTab(self._build_settings(), "Настройки")
        tabs.addTab(self._build_lists(), "Списки")
        tabs.addTab(self._build_tools(), "Сервис")
        self.setCentralWidget(tabs)
        self.refresh_all()

    def _run(self, fn, on_ok=None) -> None:
        worker = Worker(fn, self)
        self._workers.append(worker)

        def _ok(result) -> None:
            if on_ok:
                on_ok(result)
            self._workers.remove(worker)

        def _fail(message: str) -> None:
            QMessageBox.warning(self, "Ошибка", message)
            if worker in self._workers:
                self._workers.remove(worker)

        worker.ok.connect(_ok)
        worker.fail.connect(_fail)
        worker.start()

    def refresh_all(self) -> None:
        self._run(lambda: run_backend("status"), self._apply_status)
        self._run(lambda: run_backend("strategies"), self._apply_strategies)

    def _build_home(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.status_label = QLabel("Статус: неизвестно")
        self.status_label.setStyleSheet("font-size: 18px;")
        self.strategy_label = QLabel("Стратегия: —")
        self.mode_label = QLabel("")
        layout.addWidget(self.status_label)
        layout.addWidget(self.strategy_label)
        layout.addWidget(self.mode_label)

        buttons = QHBoxLayout()
        self.btn_start = QPushButton("Включить")
        self.btn_stop = QPushButton("Выключить")
        self.btn_restart = QPushButton("Перезапуск")
        self.btn_refresh = QPushButton("Обновить статус")
        buttons.addWidget(self.btn_start)
        buttons.addWidget(self.btn_stop)
        buttons.addWidget(self.btn_restart)
        buttons.addWidget(self.btn_refresh)
        layout.addLayout(buttons)

        self.autostart = QCheckBox("Автозапуск после перезагрузки")
        layout.addWidget(self.autostart)
        layout.addStretch()

        self.btn_start.clicked.connect(lambda: self._run(lambda: run_backend("start"), self._apply_status))
        self.btn_stop.clicked.connect(lambda: self._run(lambda: run_backend("stop"), self._apply_status))
        self.btn_restart.clicked.connect(lambda: self._run(lambda: run_backend("restart"), self._apply_status))
        self.btn_refresh.clicked.connect(self.refresh_all)
        self.autostart.clicked.connect(self._toggle_autostart)
        return page

    def _build_strategies(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.strategy_list = QListWidget()
        layout.addWidget(self.strategy_list)
        row = QHBoxLayout()
        apply_btn = QPushButton("Применить")
        test_btn = QPushButton("Тестировать стратегии")
        row.addWidget(apply_btn)
        row.addWidget(test_btn)
        layout.addLayout(row)
        self.strategy_log = QPlainTextEdit()
        self.strategy_log.setReadOnly(True)
        layout.addWidget(self.strategy_log)
        apply_btn.clicked.connect(self._apply_strategy)
        test_btn.clicked.connect(self._test_strategies)
        return page

    def _build_settings(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.game_mode = QComboBox()
        for key, label in GAME_LABELS.items():
            self.game_mode.addItem(label, key)
        self.game_tcp = QLineEdit("1024-65535")
        self.game_udp = QLineEdit("1024-65535")
        self.ipset_mode = QComboBox()
        for key, label in IPSET_LABELS.items():
            self.ipset_mode.addItem(label, key)
        self.youtube_mode = QComboBox()
        for key, label in YOUTUBE_LABELS.items():
            self.youtube_mode.addItem(label, key)
        self.check_updates = QCheckBox("Проверять обновления")

        form.addRow("Game Filter", self.game_mode)
        form.addRow("TCP порты", self.game_tcp)
        form.addRow("UDP порты", self.game_udp)
        form.addRow("IPSet Filter", self.ipset_mode)
        form.addRow("YouTube WS", self.youtube_mode)
        form.addRow("", self.check_updates)
        layout.addLayout(form)

        save_btn = QPushButton("Сохранить настройки")
        save_btn.clicked.connect(self._save_settings)
        layout.addWidget(save_btn)

        fake_box = QGroupBox("Active fakes")
        fake_layout = QFormLayout(fake_box)
        self.fake_active = QComboBox()
        self.fake_active.addItem("ACTIVE_DISCORD", "ACTIVE_DISCORD")
        self.fake_active.addItem("ACTIVE_GAME", "ACTIVE_GAME")
        self.fake_source = QComboBox()
        fake_layout.addRow("Заменить", self.fake_active)
        fake_layout.addRow("На файл", self.fake_source)
        replace_btn = QPushButton("Заменить fake")
        replace_btn.clicked.connect(self._replace_fake)
        fake_layout.addRow(replace_btn)
        layout.addWidget(fake_box)
        layout.addStretch()
        return page

    def _build_lists(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.list_name = QComboBox()
        for name in (
            "list-general-user.txt",
            "list-exclude-user.txt",
            "ipset-exclude-user.txt",
            "list-general.txt",
            "list-google.txt",
            "list-exclude.txt",
            "ipset-all.txt",
        ):
            self.list_name.addItem(name)
        self.list_editor = QPlainTextEdit()
        layout.addWidget(self.list_name)
        layout.addWidget(self.list_editor)
        row = QHBoxLayout()
        load_btn = QPushButton("Загрузить")
        save_btn = QPushButton("Сохранить")
        ipset_btn = QPushButton("Обновить IPSet")
        row.addWidget(load_btn)
        row.addWidget(save_btn)
        row.addWidget(ipset_btn)
        layout.addLayout(row)
        load_btn.clicked.connect(self._load_list)
        save_btn.clicked.connect(self._save_list)
        ipset_btn.clicked.connect(lambda: self._run(lambda: run_backend("update-ipset"), self._after_ipset))
        self.list_name.currentIndexChanged.connect(self._load_list)
        return page

    def _build_tools(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        diag_btn = QPushButton("Диагностика")
        hosts_btn = QPushButton("Показать hosts")
        apply_hosts_btn = QPushButton("Обновить /etc/hosts")
        updates_btn = QPushButton("Проверить обновления")
        targets_btn = QPushButton("Проверить соединение")
        for btn in (diag_btn, hosts_btn, apply_hosts_btn, updates_btn, targets_btn):
            row.addWidget(btn)
        layout.addLayout(row)

        self.diag_table = QTableWidget(0, 2)
        self.diag_table.setHorizontalHeaderLabels(["Проверка", "Результат"])
        self.diag_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.diag_table)
        self.tools_log = QPlainTextEdit()
        self.tools_log.setReadOnly(True)
        layout.addWidget(self.tools_log)

        diag_btn.clicked.connect(self._run_diagnostics)
        hosts_btn.clicked.connect(lambda: self._run(lambda: run_backend("hosts-preview"), self._show_tools))
        apply_hosts_btn.clicked.connect(self._apply_hosts)
        updates_btn.clicked.connect(lambda: self._run(lambda: run_backend("check-updates"), self._show_tools))
        targets_btn.clicked.connect(lambda: self._run(lambda: run_backend("targets"), self._show_tools))
        return page

    def _apply_status(self, status: dict) -> None:
        running = bool(status.get("running"))
        self.status_label.setText("Статус: работает" if running else "Статус: остановлен")
        self.strategy_label.setText(f"Стратегия: {status.get('strategy', '—')}")
        self.mode_label.setText(
            "Game Filter: {game} | IPSet: {ipset} | YouTube WS: {yt} | mock: {mock}".format(
                game=status.get("game_filter_mode"),
                ipset=status.get("ipset_mode"),
                yt=status.get("youtube_ws_mode"),
                mock="да" if status.get("mock") else "нет",
            )
        )
        self.autostart.blockSignals(True)
        self.autostart.setChecked(bool(status.get("autostart")))
        self.autostart.blockSignals(False)
        self._select_combo(self.game_mode, status.get("game_filter_mode"))
        self._select_combo(self.ipset_mode, status.get("ipset_mode"))
        self._select_combo(self.youtube_mode, status.get("youtube_ws_mode"))

    def _apply_strategies(self, names: list) -> None:
        current = self.strategy_label.text().replace("Стратегия: ", "")
        self.strategy_list.clear()
        for name in names:
            item = QListWidgetItem(str(name))
            self.strategy_list.addItem(item)
            if name == current:
                self.strategy_list.setCurrentItem(item)
        self._run(lambda: run_backend("fakes"), self._apply_fakes)
        self._load_list()

    def _apply_fakes(self, data: dict) -> None:
        self.fake_source.clear()
        for item in data.get("available", []):
            self.fake_source.addItem(item["file"], item["file"])

    def _toggle_autostart(self) -> None:
        value = "on" if self.autostart.isChecked() else "off"
        self._run(lambda: run_backend("autostart", value), self._apply_status)

    def _apply_strategy(self) -> None:
        item = self.strategy_list.currentItem()
        if not item:
            return
        name = item.text()

        def work():
            status = run_backend("set", "strategy", name)
            if status.get("running") and not status.get("mock"):
                return run_backend("restart")
            return status

        self._run(work, self._after_strategy)

    def _after_strategy(self, status: dict) -> None:
        self._apply_status(status)
        self.strategy_log.appendPlainText(f"Применена стратегия: {status.get('strategy')}")

    def _test_strategies(self) -> None:
        self.strategy_log.setPlainText("Тестирование стратегий...")
        self._run(lambda: run_backend("test-strategies", timeout=600), self._show_strategy_report)

    def _show_strategy_report(self, report: dict) -> None:
        lines = [f"Лучшая стратегия: {report.get('best')}"]
        for name, result in report.get("strategies", {}).items():
            mark = " ★" if name == report.get("best") else ""
            lines.append(f"{name}{mark}: {result.get('passed')}/{result.get('total')}")
        self.strategy_log.setPlainText("\n".join(lines))
        self.refresh_all()

    def _save_settings(self) -> None:
        def work():
            run_backend("set", "game_filter_mode", self.game_mode.currentData())
            run_backend("set", "game_filter_tcp", self.game_tcp.text())
            run_backend("set", "game_filter_udp", self.game_udp.text())
            run_backend("set", "ipset_mode", self.ipset_mode.currentData())
            run_backend("set", "youtube_ws_mode", self.youtube_mode.currentData())
            run_backend("set", "check_updates", "on" if self.check_updates.isChecked() else "off")
            status = run_backend("status")
            if status.get("running") and not status.get("mock"):
                return run_backend("restart")
            return status

        self._run(work, self._apply_status)

    def _replace_fake(self) -> None:
        active = self.fake_active.currentData()
        source = self.fake_source.currentData()
        if not source:
            return
        self._run(lambda: run_backend("replace-fake", active, source), lambda _: self.refresh_all())

    def _load_list(self) -> None:
        name = self.list_name.currentText()
        if not name:
            return
        self._run(lambda: run_backend("list-get", name), lambda text: self.list_editor.setPlainText(str(text or "")))

    def _save_list(self) -> None:
        name = self.list_name.currentText()
        tmp = Path.home() / ".steamdeck-zapret-list.tmp"
        tmp.write_text(self.list_editor.toPlainText(), encoding="utf-8")
        self._run(lambda: run_backend("list-set", name, str(tmp)), lambda _: QMessageBox.information(self, "Списки", "Сохранено"))

    def _after_ipset(self, result) -> None:
        QMessageBox.information(self, "IPSet", f"Список обновлён: {result}")
        self._select_combo(self.ipset_mode, "loaded")
        self._load_list()

    def _run_diagnostics(self) -> None:
        self._run(lambda: run_backend("diagnostics"), self._fill_diagnostics)

    def _fill_diagnostics(self, rows: list) -> None:
        self.diag_table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            self.diag_table.setItem(index, 0, QTableWidgetItem(row.get("name", "")))
            self.diag_table.setItem(index, 1, QTableWidgetItem(row.get("value", "")))

    def _show_tools(self, data) -> None:
        self.tools_log.setPlainText(data if isinstance(data, str) else str(data))

    def _apply_hosts(self) -> None:
        if QMessageBox.question(self, "hosts", "Записать блок Telegram в системный hosts?") != QMessageBox.Yes:
            return
        self._run(lambda: run_backend("apply-hosts"), self._show_tools)

    @staticmethod
    def _select_combo(combo: QComboBox, value) -> None:
        if value is None:
            return
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)
