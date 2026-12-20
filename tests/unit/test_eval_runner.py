from pathlib import Path

from app.evaluation.runner import (
    run_anomaly_window_suite,
    run_health_explain_suite,
    run_intent_suite,
    run_tool_sequence_suite,
)


def test_intent_eval_suite_passes_bundled_cases():
    root = Path("data/evaluation")
    rep = run_intent_suite(root)
    assert rep.failed == 0, [(r.case_id, r.detail) for r in rep.results if r.status == "fail"]


def test_tool_sequence_eval_suite_passes():
    rep = run_tool_sequence_suite(Path("data/evaluation"))
    assert rep.failed == 0, [(r.case_id, r.detail) for r in rep.results if r.status == "fail"]
    assert rep.passed >= 5


def test_health_explain_eval_suite_passes():
    rep = run_health_explain_suite(Path("data/evaluation"))
    assert rep.failed == 0


def test_anomaly_window_suite_kpi():
    rep = run_anomaly_window_suite(Path("data/evaluation"))
    assert rep.failed == 0, [(r.case_id, r.detail) for r in rep.results if r.status == "fail"]
    kpi = next((r for r in rep.results if r.case_id == "AW-KPI"), None)
    assert kpi is not None
    assert "recall=1.0" in kpi.detail or "recall=1" in kpi.detail
    assert "false_alarm_rate=0" in kpi.detail
