"""Golden-case evaluation for intent routing and RAG (no LLM required for intent suite)."""

from app.evaluation.runner import EvalReport, run_all, run_intent_suite, run_rag_suite

__all__ = ["EvalReport", "run_all", "run_intent_suite", "run_rag_suite"]
