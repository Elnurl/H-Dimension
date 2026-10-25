import datetime

import numpy as np
import pandas as pd

from app.storage.jsonutil import to_json_compatible


def test_to_json_compatible_nested_numpy_and_dates():
    payload = {
        "arr": np.array([1, 2], dtype=np.int64),
        "score": np.float32(1.5),
        "when": datetime.datetime(2026, 9, 13, 12, 0, 0),
        "ts": pd.Timestamp("2026-09-13"),
    }
    out = to_json_compatible(payload)
    assert out["arr"] == [1, 2]
    assert out["score"] == 1.5
    assert out["when"].startswith("2026-09-13T12:00:00")
    assert out["ts"].startswith("2026-09-13")
