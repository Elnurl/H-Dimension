#!/usr/bin/env python3
"""Run STDMS golden-case evaluation (intent / health / RAG)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.evaluation.runner import (  # noqa: E402
    format_report,
    run_all,
    run_anomaly_window_suite,
    run_health_explain_suite,
    run_intent_suite,
    run_rag_suite,
    run_tool_sequence_suite,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="STDMS evaluation runner")
    parser.add_argument(
        "--suite",
        choices=("all", "intent", "tool_sequence", "anomaly_windows", "health_explain", "rag"),
        default="all",
        help="Which case file(s) to run",
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=ROOT / "data" / "evaluation",
        help="Directory containing *.jsonl cases",
    )
    args = parser.parse_args()

    if args.suite == "all":
        reports = run_all(args.dir)
    elif args.suite == "intent":
        reports = [run_intent_suite(args.dir)]
    elif args.suite == "tool_sequence":
        reports = [run_tool_sequence_suite(args.dir)]
    elif args.suite == "anomaly_windows":
        reports = [run_anomaly_window_suite(args.dir)]
    elif args.suite == "health_explain":
        reports = [run_health_explain_suite(args.dir)]
    else:
        reports = [run_rag_suite(args.dir)]

    print(format_report(reports))
    failed = sum(r.failed for r in reports)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
