"""Standalone Wavelet tab. Does not start monitoring, train models, or change fusion."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.analysis.wavelet import (
    DEFAULT_LEVEL,
    DEFAULT_WAVELET,
    HOURLY_NOTE,
    analyze_channel,
    load_table,
    numeric_channel_names,
    resolve_data_path,
)
from app.ui.mpl_theme import apply_fusion_matplotlib

SourceProvider = Callable[[], list[dict[str, str]]]

_PAGE_NOTE = (
    "This tab only inspects a signal with wavelets. "
    "It does not start monitoring, train a model, or change fleet health. "
    + HOURLY_NOTE
)


class WaveletPage(QWidget):
    """Browse a CSV or monitoring-tab file and plot DWT bands."""

    def __init__(self, source_provider: Optional[SourceProvider] = None, parent=None):
        super().__init__(parent)
        self._source_provider = source_provider
        self._frame = None
        self._timestamp_column = ""
        self._last_result: dict[str, Any] | None = None
        self._build()
        self.refresh_sources()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Wavelet")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #1f2937;")
        layout.addWidget(title)

        subtitle = QLabel(_PAGE_NOTE)
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #5c6478; font-size: 12px;")
        layout.addWidget(subtitle)

        source_row = QHBoxLayout()
        source_row.addWidget(QLabel("Source"))
        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(240)
        self.source_combo.currentIndexChanged.connect(self._on_source_changed)
        source_row.addWidget(self.source_combo, 1)
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("CSV file or folder")
        source_row.addWidget(self.path_edit, 2)
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        source_row.addWidget(browse)
        layout.addLayout(source_row)

        opts = QHBoxLayout()
        opts.addWidget(QLabel("Channel"))
        self.channel_combo = QComboBox()
        self.channel_combo.setMinimumWidth(160)
        opts.addWidget(self.channel_combo)
        opts.addWidget(QLabel("Last samples"))
        self.window_spin = QSpinBox()
        self.window_spin.setRange(32, 20000)
        self.window_spin.setValue(2048)
        opts.addWidget(self.window_spin)
        opts.addWidget(QLabel("Wavelet"))
        self.wavelet_combo = QComboBox()
        self.wavelet_combo.addItems(["db4", "sym4", "haar", "coif1"])
        self.wavelet_combo.setCurrentText(DEFAULT_WAVELET)
        opts.addWidget(self.wavelet_combo)
        opts.addWidget(QLabel("Level"))
        self.level_spin = QSpinBox()
        self.level_spin.setRange(1, 8)
        self.level_spin.setValue(DEFAULT_LEVEL)
        opts.addWidget(self.level_spin)
        opts.addStretch()
        run_btn = QPushButton("Run")
        run_btn.clicked.connect(self.run_analysis)
        opts.addWidget(run_btn)
        layout.addLayout(opts)

        self.status_label = QLabel("Choose a source, then Run.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #334155; font-size: 12px;")
        layout.addWidget(self.status_label)

        self.metrics_label = QLabel("")
        self.metrics_label.setWordWrap(True)
        self.metrics_label.setStyleSheet("color: #1f2937; font-size: 13px;")
        layout.addWidget(self.metrics_label)

        self.figure = Figure(figsize=(8.5, 5.4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumHeight(360)
        layout.addWidget(self.canvas, 1)
        self._draw_empty()

    def set_source_provider(self, provider: Optional[SourceProvider]) -> None:
        self._source_provider = provider
        self.refresh_sources()

    def refresh_sources(self) -> None:
        current = self.source_combo.currentData()
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItem("Browse CSV…", "")
        data_dir = Path("data")
        if data_dir.is_dir():
            for csv_path in sorted(data_dir.glob("*.csv")):
                self.source_combo.addItem(f"data / {csv_path.name}", str(csv_path))
        if self._source_provider is not None:
            try:
                rows = list(self._source_provider() or [])
            except Exception:
                rows = []
            for row in rows:
                title = str(row.get("title") or row.get("id") or "tab")
                path = str(row.get("path") or "")
                if path:
                    self.source_combo.addItem(f"Tab / {title}", path)
        if current:
            idx = self.source_combo.findData(current)
            if idx >= 0:
                self.source_combo.setCurrentIndex(idx)
        self.source_combo.blockSignals(False)
        self._on_source_changed()

    def _on_source_changed(self) -> None:
        path = str(self.source_combo.currentData() or "")
        if path:
            self.path_edit.setText(path)
            self._load_channels()

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open telemetry CSV",
            str(Path("data")),
            "CSV files (*.csv);;All files (*.*)",
        )
        if not path:
            return
        self.path_edit.setText(path)
        idx = self.source_combo.findData(path)
        if idx >= 0:
            self.source_combo.setCurrentIndex(idx)
        else:
            self.source_combo.setCurrentIndex(0)
        self._load_channels()

    def _load_channels(self) -> None:
        path = self.path_edit.text().strip()
        self.channel_combo.clear()
        self._frame = None
        if not path:
            return
        try:
            frame, ts_col = load_table(path)
        except Exception as exc:
            self.status_label.setText(str(exc))
            return
        self._frame = frame
        self._timestamp_column = ts_col
        names = numeric_channel_names(frame, ts_col)
        self.channel_combo.addItems(names)
        resolved = resolve_data_path(path)
        self.status_label.setText(f"Loaded {resolved.name}: {len(frame)} rows, {len(names)} channels.")

    def run_analysis(self) -> dict[str, Any] | None:
        path = self.path_edit.text().strip()
        if path:
            self._load_channels()
        if self._frame is None:
            self.status_label.setText("Load a CSV first.")
            return None
        channel = self.channel_combo.currentText().strip()
        if not channel:
            self.status_label.setText("No numeric channel available.")
            return None
        series = self._frame[channel]
        window = int(self.window_spin.value())
        if len(series) > window:
            series = series.tail(window)
        try:
            result = analyze_channel(
                series,
                wavelet=self.wavelet_combo.currentText(),
                level=int(self.level_spin.value()),
            )
        except Exception as exc:
            self.status_label.setText(str(exc))
            return None
        self._last_result = result
        self._render(channel, result)
        return result

    def _render(self, channel: str, result: dict[str, Any]) -> None:
        energies = result.get("energies") or {}
        energy_txt = "  ".join(f"{k}={v:.4g}" for k, v in energies.items())
        self.metrics_label.setText(
            f"Channel {channel}  ·  n={result['n_samples']}  ·  "
            f"{result['wavelet']} L{result['level']}  ·  "
            f"entropy={result['entropy']:.4f}  ·  "
            f"recon RMS={result['reconstruction_rms']:.3e}  ·  "
            f"residual RMS={result['residual_rms']:.4g}\n{energy_txt}"
        )
        self.status_label.setText("Wavelet run finished. Monitoring and models were not changed.")

        self.figure.clear()
        axes = self.figure.subplots(2, 2)
        apply_fusion_matplotlib(self.figure)
        x = np.arange(int(result["n_samples"]))
        axes[0, 0].plot(x, result["original"], color="#1d4ed8", linewidth=1.0)
        axes[0, 0].set_title("Original")
        axes[0, 1].plot(x, result["approximation"], color="#0f766e", linewidth=1.0)
        axes[0, 1].set_title("Approximation (slow)")
        axes[1, 0].plot(x, result["detail"], color="#b45309", linewidth=1.0)
        axes[1, 0].set_title("Finest detail")
        labels = list(energies.keys())
        axes[1, 1].bar(labels, [energies[k] for k in labels], color="#334155")
        axes[1, 1].set_title("Band energy")
        for axis in axes.ravel():
            apply_fusion_matplotlib(self.figure, axis)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def _draw_empty(self) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        apply_fusion_matplotlib(self.figure, ax)
        ax.set_title("Run wavelet analysis to plot bands")
        ax.set_xticks([])
        ax.set_yticks([])
        self.canvas.draw_idle()
