"""Labeled anomaly windows → recall / false-alarm KPI (C3).

Protocol (matches live monitoring score fusion, offline, no UI):
1. Train IQR + Z-Score on the *clean* prefix of a window CSV.
2. Predict on the *eval* suffix (or full frame if labeled Healthy).
3. Fuse model scores with the same max(score_norm, anomaly_ratio) rule as CustomMonitoringTab.
4. Classify with a fixed decision threshold (default 0.6).

Labels live in ``data/evaluation/anomaly_window_cases.jsonl``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.models.fusion import FusionEngine
from app.models.detectors import AnomalyDetectionModel

DEFAULT_THRESHOLD = 0.6
ELEVATED = frozenset({"Warning", "Critical"})


def synthesize_nominal_frame(n: int = 240, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=float)
    return pd.DataFrame(
        {
            "battery_voltage": 28.0 + 0.15 * np.sin(t / 18.0) + rng.normal(0, 0.02, n),
            "soc": 70.0 + 2.0 * np.sin(t / 40.0) + rng.normal(0, 0.15, n),
            "electronics_temp": 25.0 + 1.5 * np.sin(t / 25.0) + rng.normal(0, 0.1, n),
        }
    )


def synthesize_spike_frame(
    n: int = 240,
    *,
    clean: int = 160,
    seed: int = 11,
    spike_scale: float = 8.0,
) -> pd.DataFrame:
    """Nominal prefix + strong spike suffix (label = Warning/Critical on suffix)."""
    df = synthesize_nominal_frame(n=n, seed=seed)
    spike = slice(int(clean), n)
    df.loc[df.index[spike], "battery_voltage"] += spike_scale
    df.loc[df.index[spike], "electronics_temp"] += spike_scale * 1.2
    df.loc[df.index[spike], "soc"] -= spike_scale * 0.8
    return df


def ensure_anomaly_window_fixtures(eval_dir: Path) -> Path:
    """Write small CSV fixtures if missing. Returns windows directory."""
    windows = eval_dir / "anomaly_windows"
    windows.mkdir(parents=True, exist_ok=True)
    fixtures = {
        "healthy_nominal.csv": synthesize_nominal_frame(n=240, seed=7),
        "warning_voltage_spike.csv": synthesize_spike_frame(n=240, clean=160, seed=11, spike_scale=8.0),
        "critical_thermal_spike.csv": synthesize_spike_frame(n=240, clean=150, seed=19, spike_scale=14.0),
        "healthy_quiet.csv": synthesize_nominal_frame(n=200, seed=3),
        "warning_soc_drop.csv": synthesize_spike_frame(n=220, clean=140, seed=23, spike_scale=6.5),
    }
    for name, frame in fixtures.items():
        path = windows / name
        if not path.is_file():
            frame.to_csv(path, index=False)
    return windows


def _model_cycle_score(model: AnomalyDetectionModel, predict_df: pd.DataFrame) -> tuple[float, int]:
    scores, anomalies = model.predict(predict_df)
    if scores is None:
        raise RuntimeError(f"predict failed: {anomalies}")
    score_arr = np.asarray(scores, dtype=float).ravel()
    score_arr = score_arr[np.isfinite(score_arr)]
    if len(score_arr) == 0:
        raise RuntimeError("empty scores")
    anomaly_arr = np.asarray(anomalies).ravel() if anomalies is not None else np.array([], dtype=float)
    if anomaly_arr.size > 0:
        if anomaly_arr.dtype == bool:
            anomaly_count = int(np.sum(anomaly_arr))
        else:
            anomaly_count = int(np.sum(anomaly_arr == -1))
    else:
        anomaly_count = 0
    anomaly_ratio = anomaly_count / max(len(predict_df), 1)
    score_norm = float(np.mean(np.abs(score_arr)))
    score_norm = score_norm / (score_norm + 1.0)
    return float(max(score_norm, anomaly_ratio)), anomaly_count


def score_labeled_window(
    csv_path: Path,
    *,
    train_rows: int,
    threshold: float = DEFAULT_THRESHOLD,
    baseline_csv: Path | None = None,
    eval_from_row: int | None = None,
) -> dict[str, Any]:
    """Score a window with the live fusion rule.

    Training uses ``baseline_csv`` when provided (shared nominal reference);
    otherwise the first ``train_rows`` of the window. Evaluation uses the
    suffix starting at ``eval_from_row`` (default: ``train_rows`` when no
    baseline, else 0 / full frame).
    """
    df = pd.read_csv(csv_path)
    if df.empty or len(df) < 40:
        raise ValueError(f"window too small: {csv_path}")

    if baseline_csv is not None and Path(baseline_csv).is_file():
        train_df = pd.read_csv(baseline_csv)
        start = int(eval_from_row) if eval_from_row is not None else 0
        eval_df = df.iloc[start:].copy() if start > 0 else df.copy()
    else:
        n_train = max(30, min(int(train_rows), len(df) - 10))
        train_df = df.iloc[:n_train].copy()
        start = int(eval_from_row) if eval_from_row is not None else n_train
        eval_df = df.iloc[start:].copy()
        if eval_df.empty:
            eval_df = df.copy()

    if train_df.empty or eval_df.empty:
        raise ValueError(f"empty train/eval split for {csv_path}")

    models: dict[str, AnomalyDetectionModel] = {}
    for mtype in ("iqr_(interquartile_range)", "z-score"):
        m = AnomalyDetectionModel(model_type=mtype)
        ok, msg = m.train(train_df)
        if not ok:
            raise RuntimeError(f"{mtype} train failed: {msg}")
        models[mtype] = m

    all_scores: dict[str, float] = {}
    anomaly_counts: dict[str, int] = {}
    for name, model in models.items():
        score, count = _model_cycle_score(model, eval_df)
        all_scores[name] = score
        anomaly_counts[name] = count

    fused = FusionEngine(base_threshold=float(threshold)).fuse(all_scores)
    health, is_warning, is_critical = FusionEngine.classify(fused, float(threshold))
    return {
        "health_state": health,
        "fused_score": round(float(fused), 4),
        "threshold": float(threshold),
        "is_elevated": health in ELEVATED,
        "model_scores": all_scores,
        "anomaly_counts": anomaly_counts,
        "train_rows": int(len(train_df)),
        "eval_rows": int(len(eval_df)),
        "is_warning": bool(is_warning),
        "is_critical": bool(is_critical),
    }


def summarize_kpi(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate hit-rate / false-alarm counts across labeled windows."""
    labeled_pos = [r for r in rows if str(r.get("expected_health") or "") in ELEVATED]
    labeled_neg = [r for r in rows if str(r.get("expected_health") or "") == "Healthy"]
    hits = sum(1 for r in labeled_pos if r.get("predicted_elevated"))
    misses = len(labeled_pos) - hits
    false_alarms = sum(1 for r in labeled_neg if r.get("predicted_elevated"))
    true_neg = len(labeled_neg) - false_alarms
    recall = (hits / len(labeled_pos)) if labeled_pos else None
    false_alarm_rate = (false_alarms / len(labeled_neg)) if labeled_neg else None
    return {
        "labeled_anomalies": len(labeled_pos),
        "hits": hits,
        "misses": misses,
        "recall": recall,
        "labeled_healthy": len(labeled_neg),
        "false_alarms": false_alarms,
        "true_negatives": true_neg,
        "false_alarm_rate": false_alarm_rate,
    }
