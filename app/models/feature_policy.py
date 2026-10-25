"""Which telemetry columns must not enter train / predict / drift."""

from __future__ import annotations

from typing import Iterable

# Orbit / ops flags: they flip every pass and look like concept drift.
ML_EXCLUDED_FEATURE_NAMES = frozenset({
    "eclipse",
    "sun_factor",
    "mission_mode",
})


def is_excluded_ml_feature(name: object) -> bool:
    return str(name or "").strip().lower() in ML_EXCLUDED_FEATURE_NAMES


def filter_ml_feature_names(names: Iterable[object]) -> list[str]:
    return [str(n) for n in names if not is_excluded_ml_feature(n)]


def drop_excluded_ml_features(df):
    """Return a frame without orbit-flag columns. Leaves None / empty as-is."""
    if df is None:
        return df
    try:
        if getattr(df, "empty", False) and not list(getattr(df, "columns", [])):
            return df
        drop = [c for c in df.columns if is_excluded_ml_feature(c)]
    except Exception:
        return df
    if not drop:
        return df
    return df.drop(columns=drop, errors="ignore")
