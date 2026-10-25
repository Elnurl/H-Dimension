from pathlib import Path

from app.evaluation.runner import run_health_explain_suite, run_intent_suite


def test_intent_eval_suite_passes_bundled_cases():
    root = Path("data/evaluation")
    rep = run_intent_suite(root)
    assert rep.failed == 0, [(r.case_id, r.detail) for r in rep.results if r.status == "fail"]


def test_health_explain_eval_suite_passes():
    rep = run_health_explain_suite(Path("data/evaluation"))
    assert rep.failed == 0
