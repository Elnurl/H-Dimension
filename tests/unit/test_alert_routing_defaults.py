"""MVP trust: alert channels default OFF."""

from __future__ import annotations

import logging
from pathlib import Path

from app.alerts.policy import load_alert_routing_config


def test_default_alert_channels_are_disabled(tmp_path: Path):
    path = tmp_path / "alert_routing_config.json"
    cfg = load_alert_routing_config(str(path), logging.getLogger("test"))
    channels = cfg.get("channels") or {}
    assert channels["email"]["enabled"] is False
    assert channels["webhook"]["enabled"] is False
    assert channels["pagerduty"]["enabled"] is False
