"""Standalone wavelet analysis.

This module is isolated from monitoring tabs, model train/predict, drift, and fusion.
It only decomposes a numeric series and returns energies, entropy, and residuals.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

DEFAULT_WAVELET = "db4"
DEFAULT_LEVEL = 4
DEFAULT_MODE = "periodization"
MIN_SAMPLES = 16
HOURLY_NOTE = (
    "Hourly telemetry cannot show sub-hour jitter. "
    "Use this view for slow drift and band energy, not vibration diagnosis."
)


def _require_pywt():
    try:
        import pywt
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ImportError(
            "PyWavelets is required for the Wavelet tab. "
            "Install with: pip install PyWavelets"
        ) from exc
    return pywt


def prepare_series(values: Sequence[Any] | np.ndarray | pd.Series) -> np.ndarray:
    """Return a finite 1-D float series. Short gaps are filled; remaining NaNs dropped."""
    series = pd.to_numeric(pd.Series(values), errors="coerce")
    series = series.interpolate(limit_direction="both")
    arr = series.to_numpy(dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size < MIN_SAMPLES:
        raise ValueError(f"Need at least {MIN_SAMPLES} finite samples, got {arr.size}.")
    return arr


def max_decomposition_level(n_samples: int, wavelet: str = DEFAULT_WAVELET) -> int:
    pywt = _require_pywt()
    wavelet_obj = pywt.Wavelet(wavelet)
    return int(pywt.dwt_max_level(int(n_samples), wavelet_obj.dec_len))


def _clip_level(n_samples: int, wavelet: str, level: int) -> int:
    allowed = max_decomposition_level(n_samples, wavelet)
    if allowed < 1:
        raise ValueError("Series is too short for a wavelet decomposition.")
    return max(1, min(int(level), allowed))


def _trim(signal: np.ndarray, n: int) -> np.ndarray:
    out = np.asarray(signal, dtype=float).reshape(-1)
    if out.size > n:
        return out[:n]
    if out.size < n:
        pad = np.full(n - out.size, out[-1] if out.size else 0.0)
        return np.concatenate([out, pad])
    return out


def band_energies(coeffs: Sequence[np.ndarray]) -> dict[str, float]:
    energies: dict[str, float] = {}
    last = len(coeffs) - 1
    for idx, coeff in enumerate(coeffs):
        arr = np.asarray(coeff, dtype=float)
        energy = float(np.sum(np.square(arr)))
        if idx == 0:
            energies["A"] = energy
        else:
            energies[f"D{last - idx + 1}"] = energy
    return energies


def energy_entropy(energies: Mapping[str, float]) -> float:
    values = np.asarray(list(energies.values()), dtype=float)
    total = float(np.sum(values))
    if total <= 0:
        return 0.0
    probs = values / total
    probs = probs[probs > 0]
    return float(-np.sum(probs * np.log(probs)))


def reconstruct(coeffs: Sequence[np.ndarray], wavelet: str, mode: str, n: int) -> np.ndarray:
    pywt = _require_pywt()
    rec = pywt.waverec(list(coeffs), wavelet, mode=mode)
    return _trim(rec, n)


def reconstruction_rms(original: np.ndarray, reconstructed: np.ndarray) -> float:
    delta = np.asarray(original, dtype=float) - np.asarray(reconstructed, dtype=float)
    return float(np.sqrt(np.mean(np.square(delta))))


def denoise_coefficients(
    coeffs: Sequence[np.ndarray],
) -> tuple[list[np.ndarray], float]:
    """Soft-threshold detail bands. Approximation is left unchanged."""
    pywt = _require_pywt()
    detail = np.asarray(coeffs[-1], dtype=float)
    mad = float(np.median(np.abs(detail))) if detail.size else 0.0
    sigma = mad / 0.6745 if mad > 0 else 0.0
    n = int(sum(len(c) for c in coeffs))
    threshold = float(sigma * np.sqrt(2.0 * np.log(max(n, 2))))
    cleaned = [np.asarray(coeffs[0], dtype=float)]
    for coeff in coeffs[1:]:
        cleaned.append(pywt.threshold(np.asarray(coeff, dtype=float), threshold, mode="soft"))
    return cleaned, threshold


def analyze_channel(
    values: Sequence[Any] | np.ndarray | pd.Series,
    *,
    wavelet: str = DEFAULT_WAVELET,
    level: int = DEFAULT_LEVEL,
    mode: str = DEFAULT_MODE,
    denoise: bool = True,
) -> dict[str, Any]:
    """Decompose one channel and return energies, entropy, and residuals."""
    pywt = _require_pywt()
    original = prepare_series(values)
    n = int(original.size)
    used_level = _clip_level(n, wavelet, level)
    coeffs = pywt.wavedec(original, wavelet, mode=mode, level=used_level)
    reconstructed = reconstruct(coeffs, wavelet, mode, n)
    rec_rms = reconstruction_rms(original, reconstructed)
    energies = band_energies(coeffs)
    entropy = energy_entropy(energies)

    approximation = reconstruct(
        [coeffs[0]] + [np.zeros_like(c) for c in coeffs[1:]],
        wavelet,
        mode,
        n,
    )
    finest_detail = reconstruct(
        [np.zeros_like(coeffs[0])]
        + [np.zeros_like(c) for c in coeffs[1:-1]]
        + [coeffs[-1]],
        wavelet,
        mode,
        n,
    )

    denoised = reconstructed.copy()
    residual = original - reconstructed
    threshold = 0.0
    residual_rms = rec_rms
    if denoise:
        cleaned, threshold = denoise_coefficients(coeffs)
        denoised = reconstruct(cleaned, wavelet, mode, n)
        residual = original - denoised
        residual_rms = reconstruction_rms(original, denoised)

    return {
        "ok": True,
        "n_samples": n,
        "wavelet": wavelet,
        "level": used_level,
        "mode": mode,
        "energies": energies,
        "entropy": entropy,
        "reconstruction_rms": rec_rms,
        "residual_rms": residual_rms,
        "denoise_threshold": threshold,
        "original": original,
        "reconstructed": reconstructed,
        "approximation": approximation,
        "detail": finest_detail,
        "denoised": denoised,
        "residual": residual,
        "note": HOURLY_NOTE,
    }


def numeric_channel_names(frame: pd.DataFrame, timestamp_column: str = "") -> list[str]:
    names: list[str] = []
    skip = {str(timestamp_column).strip()} if timestamp_column else set()
    for col in frame.columns:
        name = str(col)
        if name in skip:
            continue
        numeric = pd.to_numeric(frame[col], errors="coerce")
        if numeric.notna().sum() >= MIN_SAMPLES:
            names.append(name)
    return names


def analyze_frame(
    frame: pd.DataFrame,
    columns: Optional[Iterable[str]] = None,
    *,
    timestamp_column: str = "",
    wavelet: str = DEFAULT_WAVELET,
    level: int = DEFAULT_LEVEL,
    mode: str = DEFAULT_MODE,
    denoise: bool = True,
) -> dict[str, dict[str, Any]]:
    selected = list(columns) if columns is not None else numeric_channel_names(frame, timestamp_column)
    results: dict[str, dict[str, Any]] = {}
    for name in selected:
        if name not in frame.columns:
            continue
        results[str(name)] = analyze_channel(
            frame[name],
            wavelet=wavelet,
            level=level,
            mode=mode,
            denoise=denoise,
        )
    if not results:
        raise ValueError("No numeric channels with enough samples.")
    return results


def resolve_data_path(path: str | Path) -> Path:
    """Return a CSV file. If ``path`` is a folder, pick the newest CSV."""
    target = Path(path)
    if target.is_file():
        return target
    if target.is_dir():
        files = sorted(target.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            raise FileNotFoundError(f"No CSV files in folder: {target}")
        return files[0]
    raise FileNotFoundError(f"Data path not found: {target}")


def load_table(path: str | Path) -> tuple[pd.DataFrame, str]:
    """Load CSV/JSON into a frame and return (frame, timestamp_column)."""
    from app.ingestion.data_reader import DataReader

    csv_path = resolve_data_path(path)
    suffix = csv_path.suffix.lower()
    if suffix == ".json":
        ok, message, result = DataReader.load_json(str(csv_path))
    else:
        ok, message, result = DataReader.load_csv(str(csv_path))
    if not ok or result is None:
        raise ValueError(message)
    return result.dataframe, result.timestamp_column
