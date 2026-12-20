"""Reject reason — proactive suppression and prompt context."""

from pathlib import Path

from app.agent.draft_feedback import operator_reject_context_for_prompt, proactive_suppressed_by_rejection
from app.agent.proactive import clear_dedupe_cache, proactive_actions_from_tabs
from app.models.registry import ModelRegistry


class _Host:
    def __init__(self, registry: ModelRegistry):
        self.model_registry = registry


def test_proactive_suppressed_after_reject_alert(tmp_path: Path):
    registry = ModelRegistry(db_path=str(tmp_path / "r.sqlite"))
    draft_id = registry.create_draft_alert(
        tab_id="t-1",
        kind="alert",
        proposed_message="Proactive alert for X",
        severity="WARNING",
    )
    registry.resolve_draft_alert(
        draft_id, "rejected", actioned_by="op", reject_reason="Already monitoring — do not alert"
    )
    host = _Host(registry)
    ctx = operator_reject_context_for_prompt(host)
    assert "Already monitoring" in ctx
    assert proactive_suppressed_by_rejection(host, "t-1", "alert")

    clear_dedupe_cache()
    tabs = [
        {
            "tab_id": "t-1",
            "title": "X",
            "snapshot": {
                "title": "X",
                "health_state": "warning",
                "drift": False,
                "obs_ok": True,
                "fusion_score": 0.7,
                "monitoring_active": True,
            },
        }
    ]
    actions = proactive_actions_from_tabs(tabs, dedupe_seconds=60, host=host)
    assert not any(a.get("tool") == "propose_alert" for a in actions)