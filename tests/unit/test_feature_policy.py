import pandas as pd

from app.ingestion.folder_loader import numeric_features
from app.models.feature_policy import (
    drop_excluded_ml_features,
    filter_ml_feature_names,
    is_excluded_ml_feature,
)


def test_orbit_flags_are_excluded():
    assert is_excluded_ml_feature("eclipse")
    assert is_excluded_ml_feature("Sun_Factor")
    assert is_excluded_ml_feature("MISSION_MODE")
    assert not is_excluded_ml_feature("battery_voltage")


def test_filter_and_drop_orbit_columns():
    assert filter_ml_feature_names(["battery_voltage", "eclipse", "sun_factor"]) == [
        "battery_voltage"
    ]
    df = pd.DataFrame({"battery_voltage": [1.0], "eclipse": [0], "sun_factor": [1.0]})
    out = drop_excluded_ml_features(df)
    assert list(out.columns) == ["battery_voltage"]


def test_numeric_features_drops_orbit_flags():
    df = pd.DataFrame(
        {
            "battery_voltage": [12.1],
            "eclipse": [1],
            "mission_mode": [0],
            "packet_loss": [0.01],
        }
    )
    assert numeric_features(df) == ["battery_voltage", "packet_loss"]
    assert numeric_features(df, selected=["eclipse", "battery_voltage"]) == ["battery_voltage"]
