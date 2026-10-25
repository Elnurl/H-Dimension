"""Full-page activity and application log. Home no longer hosts this table."""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

_LEVEL_COLORS = {
    "warning": QColor("#b45309"),
    "error": QColor("#b91c1c"),
    "critical": QColor("#7f1d1d"),
}


def parse_security_log_line(line: str) -> dict | None:
    """Parse ``timestamp - logger - level - message``."""
    text = (line or "").strip()
    if not text:
        return None
    parts = text.split(" - ", 3)
    if len(parts) < 4:
        return None
    timestamp, logger_name, level, message = parts
    if ":" in message:
        action, details = message.split(":", 1)
        action = action.strip() or "Event"
        details = details.strip() or message
    else:
        action = "Event"
        details = message.strip()
    return {
        "time": timestamp.strip(),
        "logger": logger_name.strip(),
        "level": level.strip(),
        "action": action,
        "details": details,
    }


def read_recent_events(path: str | Path, limit: int = 250, max_bytes: int = 400_000) -> list[dict]:
    """Newest matching lines, oldest-to-newest. Reads only the file tail."""
    log_path = Path(path)
    if not log_path.is_file():
        return []
    try:
        size = log_path.stat().st_size
        with log_path.open("rb") as handle:
            if size > max_bytes:
                handle.seek(size - max_bytes)
                handle.readline()
            raw = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    events: list[dict] = []
    for line in raw.splitlines()[-max(1, int(limit)) :]:
        event = parse_security_log_line(line)
        if event is not None:
            events.append(event)
    return events


class ActivityLogPage(QWidget):
    """Scrollable log table with search and level filter."""

    def __init__(self, log_path: str | Path = "security.log", parent=None, limit: int = 250):
        super().__init__(parent)
        self._log_path = Path(log_path)
        self._limit = limit
        self._events: list[dict] = []
        self._shown: list[dict] = []
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Activity and Log")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #1f2937;")
        layout.addWidget(title)

        subtitle = QLabel(
            "Operator actions and application log. Newest events are at the top."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #5c6478; font-size: 12px;")
        layout.addWidget(subtitle)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search time, action, or details…")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self._apply_filter)
        filters.addWidget(self.search_box, 1)

        self.level_combo = QComboBox()
        self.level_combo.addItems(["All levels", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.level_combo.currentIndexChanged.connect(self._apply_filter)
        filters.addWidget(self.level_combo)

        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.reload)
        filters.addWidget(refresh)
        layout.addLayout(filters)

        self.summary = QLabel("")
        self.summary.setStyleSheet("color: #6b7280; font-size: 12px;")
        layout.addWidget(self.summary)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Time", "Level", "Action", "Details"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Interactive)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 190)
        self.table.setColumnWidth(1, 90)
        self.table.setColumnWidth(2, 220)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideRight)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSortingEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.table.itemSelectionChanged.connect(self._show_selected_detail)
        self.table.setStyleSheet(
            """
            QTableWidget {
                background: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                gridline-color: #f3f4f6;
                font-size: 13px;
            }
            QHeaderView::section {
                background: #f8fafc;
                color: #374151;
                padding: 8px;
                border: none;
                border-bottom: 1px solid #e5e7eb;
                font-weight: 600;
            }
            """
        )
        layout.addWidget(self.table, 1)

        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText("Select a row to read the full message.")
        self.detail.setFixedHeight(120)
        self.detail.setStyleSheet(
            "QPlainTextEdit { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 8px; font-size: 13px; }"
        )
        layout.addWidget(self.detail)

    def reload(self) -> None:
        try:
            self._events = read_recent_events(self._log_path, self._limit)
        except Exception:
            self._events = []
        self._apply_filter()

    def _apply_filter(self, *_args) -> None:
        query = self.search_box.text().strip().lower()
        level = self.level_combo.currentText()
        shown = []
        for event in self._events:
            if level != "All levels" and event["level"].upper() != level:
                continue
            blob = " ".join(
                (event["time"], event["level"], event["action"], event["details"], event["logger"])
            ).lower()
            if query and query not in blob:
                continue
            shown.append(event)

        shown.reverse()
        self._shown = shown
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(shown))
        for row, event in enumerate(shown):
            values = (event["time"], event["level"], event["action"], event["details"])
            color = _LEVEL_COLORS.get(event["level"].lower())
            full = f"{event['time']}  {event['level']}  {event['action']}: {event['details']}"
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                item.setToolTip(full)
                if color is not None:
                    item.setForeground(color)
                self.table.setItem(row, col, item)
        self.table.blockSignals(False)
        self.table.setUpdatesEnabled(True)
        self.detail.clear()

        if not self._log_path.is_file():
            self.summary.setText("Log file not found yet. Events appear here after the app writes them.")
        elif not shown:
            self.summary.setText("No events match this filter.")
        else:
            self.summary.setText(
                f"{len(shown)} event(s) shown · latest {self._limit} lines from {self._log_path.name}"
            )

    def _show_selected_detail(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._shown):
            self.detail.clear()
            return
        event = self._shown[row]
        self.detail.setPlainText(
            f"{event['time']}  [{event['level']}]  {event['logger']}\n"
            f"{event['action']}: {event['details']}"
        )
