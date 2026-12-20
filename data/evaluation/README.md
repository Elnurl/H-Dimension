# STDMS evaluation datasets

Golden cases for **intent routing**, **health explanation text**, and **RAG retrieval**.

Run from repo root:

```powershell
py -3.10 scripts/run_eval.py
py -3.10 scripts/run_eval.py --suite intent
py -3.10 scripts/run_eval.py --suite tool_sequence
py -3.10 scripts/run_eval.py --suite anomaly_windows
py -3.10 scripts/run_eval.py --suite rag
```

CI runs `--suite intent` and `--suite tool_sequence` on every PR.  
`anomaly_windows` measures detection KPI (recall / false alarms) — run locally or add to CI when stable.

## Files

| File | What it tests |
| --- | --- |
| `intent_cases.jsonl` | `classify_ops_intent` — no Ollama |
| `tool_sequence_cases.jsonl` | Intent → expected tool names via `required_tools` — no LLM |
| `anomaly_window_cases.jsonl` | Labeled CSV windows → hit rate / false alarms (C3) |
| `anomaly_windows/*.csv` | Synthetic nominal + injected-spike fixtures (auto-created if missing) |
| `health_explain_cases.jsonl` | Fusion vs flagged-rows sentence |
| `rag_cases.jsonl` | `search_knowledge` top hits — needs Rebuild Knowledge |

Add one JSON object per line. Re-run eval after agent/RAG changes to catch regressions.

RAG cases **skip** when the knowledge index is empty (not a failure).
