# STDMS evaluation datasets

Golden cases for **intent routing**, **health explanation text**, and **RAG retrieval**.

Run from repo root:

```powershell
py -3.10 scripts/run_eval.py
py -3.10 scripts/run_eval.py --suite intent
py -3.10 scripts/run_eval.py --suite rag
```

## Files

| File | What it tests |
| --- | --- |
| `intent_cases.jsonl` | `classify_ops_intent` — no Ollama |
| `health_explain_cases.jsonl` | Fusion vs flagged-rows sentence |
| `rag_cases.jsonl` | `search_knowledge` top hits — needs Rebuild Knowledge |

Add one JSON object per line. Re-run eval after agent/RAG changes to catch regressions.

RAG cases **skip** when the knowledge index is empty (not a failure).
