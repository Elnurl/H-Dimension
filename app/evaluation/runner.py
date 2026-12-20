"""Load JSONL golden cases and score STDMS AI components."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

DEFAULT_EVAL_DIR = Path("data") / "evaluation"


@dataclass
class CaseResult:
    case_id: str
    suite: str
    status: str  # pass | fail | skip
    detail: str = ""


@dataclass
class EvalReport:
    suite: str
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    results: list[CaseResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return self.passed + self.failed + self.skipped

    def add(self, result: CaseResult) -> None:
        self.results.append(result)
        if result.status == "pass":
            self.passed += 1
        elif result.status == "fail":
            self.failed += 1
        else:
            self.skipped += 1


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rows.append(json.loads(line))
    return rows


def _rag_index_ready() -> bool:
    try:
        from app.agent.rag.dual import dual_knowledge_status

        st = dual_knowledge_status()
        if not isinstance(st, dict):
            return False
        for key in ("space", "ground"):
            part = st.get(key) or {}
            if int(part.get("chunks") or 0) > 0:
                return True
        legacy = Path("data") / "knowledge_index" / "rag.sqlite"
        return legacy.is_file() and legacy.stat().st_size > 0
    except Exception:
        return False


def run_intent_suite(eval_dir: Optional[Path] = None) -> EvalReport:
    from app.agent.function_calling import _is_write_document_intent
    from app.agent.ops_intent import OpsIntent, classify_ops_intent, is_create_tab_intent, is_write_sop_intent

    report = EvalReport(suite="intent")
    path = (eval_dir or DEFAULT_EVAL_DIR) / "intent_cases.jsonl"
    for row in load_jsonl(path):
        cid = str(row.get("id") or "?")
        message = str(row.get("message") or "")
        expected = str(row.get("expected_intent") or "").strip()
        forbidden = [str(x) for x in (row.get("forbidden_intents") or [])]
        try:
            got = classify_ops_intent(message, host=None)
            got_val = got.value if isinstance(got, OpsIntent) else str(got)
            if expected and got_val != expected:
                report.add(
                    CaseResult(
                        cid,
                        "intent",
                        "fail",
                        f"intent={got_val}, expected={expected}",
                    )
                )
                continue
            for bad in forbidden:
                if got_val == bad:
                    report.add(
                        CaseResult(
                            cid,
                            "intent",
                            "fail",
                            f"forbidden intent {bad}",
                        )
                    )
                    break
            else:
                if row.get("must_not_be_write_document") and _is_write_document_intent(message):
                    report.add(
                        CaseResult(
                            cid,
                            "intent",
                            "fail",
                            "classified as write-document shortcut",
                        )
                    )
                    continue
                if row.get("must_be_create_tab") and not is_create_tab_intent(message):
                    report.add(CaseResult(cid, "intent", "fail", "not create_tab"))
                    continue
                if row.get("must_not_be_write_sop") and is_write_sop_intent(message):
                    report.add(CaseResult(cid, "intent", "fail", "is write_sop"))
                    continue
                report.add(CaseResult(cid, "intent", "pass", got_val))
        except Exception as exc:
            report.add(CaseResult(cid, "intent", "fail", str(exc)))
    return report


def run_rag_suite(eval_dir: Optional[Path] = None) -> EvalReport:
    from app.agent.tools import search_knowledge

    report = EvalReport(suite="rag")
    path = (eval_dir or DEFAULT_EVAL_DIR) / "rag_cases.jsonl"
    cases = load_jsonl(path)
    if not cases:
        report.add(CaseResult("—", "rag", "skip", "no rag_cases.jsonl"))
        return report
    if not _rag_index_ready():
        for row in cases:
            cid = str(row.get("id") or "?")
            if row.get("skip_if_no_index", True):
                report.add(CaseResult(cid, "rag", "skip", "knowledge index empty — Rebuild Knowledge first"))
            else:
                report.add(CaseResult(cid, "rag", "fail", "index required but missing"))
        return report

    for row in cases:
        cid = str(row.get("id") or "?")
        question = str(row.get("question") or "")
        doc_need = str(row.get("expected_doc_substring") or "")
        snippet_need = str(row.get("expected_snippet_contains") or "")
        try:
            out = search_knowledge(question, host=None)
            hits = out.get("hits") or []
            if not hits:
                report.add(CaseResult(cid, "rag", "fail", "no hits"))
                continue
            blob = " ".join(
                str(h.get("title") or "") + " " + str(h.get("snippet") or "") + " " + str(h.get("path") or "")
                for h in hits[:6]
            ).lower()
            if doc_need and doc_need.lower() not in blob:
                report.add(CaseResult(cid, "rag", "fail", f"doc substring {doc_need!r} not in top hits"))
                continue
            if snippet_need and snippet_need.lower() not in blob:
                report.add(CaseResult(cid, "rag", "fail", f"snippet {snippet_need!r} not in top hits"))
                continue
            report.add(CaseResult(cid, "rag", "pass", f"{len(hits)} hit(s)"))
        except Exception as exc:
            report.add(CaseResult(cid, "rag", "fail", str(exc)))
    return report


def run_tool_sequence_suite(eval_dir: Optional[Path] = None) -> EvalReport:
    """Intent → required tool set (no LLM). MVP C2 thin gate."""
    from app.agent.ops_intent import OpsIntent, classify_ops_intent, required_tools

    report = EvalReport(suite="tool_sequence")
    path = (eval_dir or DEFAULT_EVAL_DIR) / "tool_sequence_cases.jsonl"
    for row in load_jsonl(path):
        cid = str(row.get("id") or "?")
        message = str(row.get("message") or "")
        expected_intent = str(row.get("expected_intent") or "").strip()
        expected_any = [str(x) for x in (row.get("expected_any_tool") or [])]
        try:
            got = classify_ops_intent(message, host=None)
            got_val = got.value if isinstance(got, OpsIntent) else str(got)
            if expected_intent and got_val != expected_intent:
                report.add(
                    CaseResult(
                        cid,
                        "tool_sequence",
                        "fail",
                        f"intent={got_val}, expected={expected_intent}",
                    )
                )
                continue
            tools = required_tools(got if isinstance(got, OpsIntent) else OpsIntent(got_val))
            if expected_any and not any(t in tools for t in expected_any):
                report.add(
                    CaseResult(
                        cid,
                        "tool_sequence",
                        "fail",
                        f"none of {expected_any} in required_tools={sorted(tools)}",
                    )
                )
                continue
            if not tools and expected_any:
                report.add(
                    CaseResult(cid, "tool_sequence", "fail", "required_tools empty")
                )
                continue
            report.add(
                CaseResult(
                    cid,
                    "tool_sequence",
                    "pass",
                    f"{got_val} → {', '.join(sorted(tools)[:4])}",
                )
            )
        except Exception as exc:
            report.add(CaseResult(cid, "tool_sequence", "fail", str(exc)))
    return report


def run_health_explain_suite(eval_dir: Optional[Path] = None) -> EvalReport:
    from app.monitoring.health_explain import explain_health_decision

    report = EvalReport(suite="health_explain")
    path = (eval_dir or DEFAULT_EVAL_DIR) / "health_explain_cases.jsonl"
    for row in load_jsonl(path):
        cid = str(row.get("id") or "?")
        text = explain_health_decision(
            health_state=str(row.get("health_state") or ""),
            fused_score=float(row.get("fused_score") or 0),
            threshold=float(row.get("threshold") or 0),
            anomaly_counts=row.get("anomaly_counts") or {},
            row_count=int(row.get("row_count") or 0),
        )
        for needle in row.get("must_contain") or []:
            if str(needle) not in text:
                report.add(CaseResult(cid, "health_explain", "fail", f"missing {needle!r} in {text!r}"))
                break
        else:
            for bad in row.get("must_not_contain") or []:
                if str(bad) in text:
                    report.add(CaseResult(cid, "health_explain", "fail", f"unexpected {bad!r}"))
                    break
            else:
                report.add(CaseResult(cid, "health_explain", "pass", text[:80]))
    return report


def run_anomaly_window_suite(eval_dir: Optional[Path] = None) -> EvalReport:
    """Labeled CSV windows → hit rate / false alarms (C3 KPI)."""
    from app.evaluation.anomaly_windows import (
        ELEVATED,
        ensure_anomaly_window_fixtures,
        score_labeled_window,
        summarize_kpi,
    )

    report = EvalReport(suite="anomaly_windows")
    root = eval_dir or DEFAULT_EVAL_DIR
    ensure_anomaly_window_fixtures(root)
    path = root / "anomaly_window_cases.jsonl"
    kpi_rows: list[dict] = []
    for row in load_jsonl(path):
        cid = str(row.get("id") or "?")
        csv_rel = str(row.get("csv") or "")
        csv_path = root / csv_rel
        baseline_rel = row.get("baseline_csv")
        baseline = (root / str(baseline_rel)) if baseline_rel else None
        expected = str(row.get("expected_health") or "Healthy")
        expect_elevated = bool(row.get("expected_elevated", expected in ELEVATED))
        accept_any = bool(row.get("accept_any_elevated", False))
        try:
            scored = score_labeled_window(
                csv_path,
                train_rows=int(row.get("train_rows") or 120),
                threshold=float(row.get("threshold") or 0.6),
                baseline_csv=baseline,
                eval_from_row=row.get("eval_from_row"),
            )
            got = str(scored.get("health_state") or "")
            elevated = bool(scored.get("is_elevated"))
            kpi_rows.append(
                {
                    "id": cid,
                    "expected_health": expected,
                    "predicted_elevated": elevated,
                    "predicted_health": got,
                    "fused_score": scored.get("fused_score"),
                }
            )
            if expect_elevated:
                ok = elevated if accept_any else (got == expected or got in ELEVATED)
            else:
                ok = not elevated
            if ok:
                report.add(
                    CaseResult(
                        cid,
                        "anomaly_windows",
                        "pass",
                        f"{got} fusion={scored.get('fused_score')}",
                    )
                )
            else:
                report.add(
                    CaseResult(
                        cid,
                        "anomaly_windows",
                        "fail",
                        f"got {got} elevated={elevated}, expected {expected} elevated={expect_elevated}",
                    )
                )
        except Exception as exc:
            report.add(CaseResult(cid, "anomaly_windows", "fail", str(exc)))

    kpi = summarize_kpi(kpi_rows)
    recall = kpi.get("recall")
    far = kpi.get("false_alarm_rate")
    detail = (
        f"KPI recall={recall if recall is None else round(recall, 3)} "
        f"({kpi.get('hits')}/{kpi.get('labeled_anomalies')} hits); "
        f"false_alarm_rate={far if far is None else round(far, 3)} "
        f"({kpi.get('false_alarms')}/{kpi.get('labeled_healthy')} FA)"
    )
    report.add(CaseResult("AW-KPI", "anomaly_windows", "pass" if report.failed == 0 else "fail", detail))
    return report


def run_all(eval_dir: Optional[Path] = None) -> list[EvalReport]:
    root = eval_dir or DEFAULT_EVAL_DIR
    return [
        run_intent_suite(root),
        run_tool_sequence_suite(root),
        run_anomaly_window_suite(root),
        run_health_explain_suite(root),
        run_rag_suite(root),
    ]


def format_report(reports: list[EvalReport]) -> str:
    lines: list[str] = []
    for rep in reports:
        lines.append(f"=== {rep.suite} === pass={rep.passed} fail={rep.failed} skip={rep.skipped}")
        for r in rep.results:
            if r.status == "pass":
                continue
            lines.append(f"  [{r.status}] {r.case_id}: {r.detail}")
    total_fail = sum(r.failed for r in reports)
    lines.append(f"TOTAL failures: {total_fail}")
    return "\n".join(lines)
