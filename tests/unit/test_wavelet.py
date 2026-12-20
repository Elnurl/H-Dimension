from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.analysis.wavelet import (
    analyze_channel,
    analyze_frame,
    energy_entropy,
    load_table,
    numeric_channel_names,
    resolve_data_path,
)


def test_full_reconstruction_is_nearly_lossless():
    t = np.linspace(0, 8 * np.pi, 256)
    signal = np.sin(t) + 0.15 * np.sin(7 * t)
    result = analyze_channel(signal, denoise=False)
    assert result["reconstruction_rms"] < 1e-10
    assert result["level"] >= 1
    assert "A" in result["energies"]
    assert "D1" in result["energies"]


def test_denoise_residual_is_finite_and_entropy_non_negative():
    rng = np.random.default_rng(0)
    t = np.linspace(0, 4 * np.pi, 256)
    signal = np.sin(t) + 0.05 * rng.normal(size=t.size)
    result = analyze_channel(signal, denoise=True)
    assert np.isfinite(result["residual_rms"])
    assert result["entropy"] >= 0.0
    assert result["residual"].shape == result["original"].shape


def test_entropy_zero_when_no_energy():
    assert energy_entropy({"A": 0.0, "D1": 0.0}) == 0.0


def test_short_series_rejected():
    with pytest.raises(ValueError, match="at least"):
        analyze_channel([1.0, 2.0, 3.0])


def test_analyze_frame_and_csv_roundtrip(tmp_path: Path):
    path = tmp_path / "wave.csv"
    n = 128
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=n, freq="h"),
            "battery_temp": np.linspace(20.0, 22.0, n) + 0.1 * np.sin(np.arange(n) / 3),
            "bus_voltage": np.linspace(28.0, 27.5, n),
        }
    )
    frame.to_csv(path, index=False)
    loaded, ts_col = load_table(path)
    names = numeric_channel_names(loaded, ts_col)
    assert "battery_temp" in names
    results = analyze_frame(loaded, names, timestamp_column=ts_col)
    assert set(results) == set(names)
    assert results["battery_temp"]["reconstruction_rms"] < 1e-8


def test_resolve_folder_picks_csv(tmp_path: Path):
    csv_path = tmp_path / "a.csv"
    csv_path.write_text("time,value\n2024-01-01,1\n", encoding="utf-8")
    assert resolve_data_path(tmp_path) == csv_path


def test_wavelet_page_runs_on_csv(tmp_path: Path):
    pytest.importorskip("PyQt5")
    pytest.importorskip("matplotlib")
    from PyQt5.QtWidgets import QApplication

    from app.ui.wavelet_page import WaveletPage

    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    path = tmp_path / "ui.csv"
    n = 128
    pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=n, freq="h"),
            "value": np.sin(np.linspace(0, 6, n)),
        }
    ).to_csv(path, index=False)

    page = WaveletPage()
    page.path_edit.setText(str(path))
    result = page.run_analysis()
    assert result is not None
    assert result["ok"] is True
    assert page.metrics_label.text()
    page.close()
