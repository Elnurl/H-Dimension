# SDA v4.0 — Systems Engineering audit

**Audit date context:** MVP landing plan execution.  
**Related:** [MVP-definition.md](MVP-definition.md), [TODO-hardening.md](TODO-hardening.md), [demo-checklist.md](demo-checklist.md).

## 1. Mission / ops layer

| Item | Finding |
|------|---------|
| Primary user | Local operator (desktop sign-in) |
| MVP mission | Live telemetry health monitoring + human-gated agent drafts |
| Success | Repeatable path without developer (data → tab → train → monitor → Why) |
| Residual | Tab titles may still be messy on old configs; rename via Edit Config |

## 2. Runtime layer

| Component | Binding / path | MVP note |
|-----------|----------------|----------|
| Desktop UI | PyQt (`.\run.bat`) | Primary surface |
| Observability | `127.0.0.1:9108` | Local metrics/healthz |
| Agent API | `127.0.0.1:8765` | Loopback; LLM optional via Ollama |
| Model registry | `data/model_registry.sqlite` | Drafts, retrain, Reject reason |
| Knowledge | `data/knowledge*` + index | RAG optional for MVP demo |
| Live feed | External generator → CSV folder | Operator-owned |

## 3. Trust / egress layer

| Risk | Severity | Mitigation (MVP) | Residual |
|------|----------|------------------|----------|
| SMTP/webhook/PagerDuty send telemetry summaries off-box | High if enabled silently | Channels default **OFF**; tab email default OFF; UI tooltip on email alerts | Operator can still enable |
| Plaintext SMTP password on disk | Medium | Save always blanks `smtp_password`; prefer env/keyring | Legacy files until next Save |
| Agent mutates fleet without consent | High | Propose → Approve only for critical actions | LLM can still *propose* noise |
| Reject without learning | Medium | Reject reason + suppress + prompt context | Not model fine-tune |
| Secrets in git | High | `.gitignore` for users/email/keys | Operator must not force-add |

## 4. Evidence layer

| Gate | Location | CI |
|------|----------|-----|
| Intent golden cases | `data/evaluation/intent_cases.jsonl` | Yes (`--suite intent`) |
| Tool-sequence cases | `data/evaluation/tool_sequence_cases.jsonl` | Via unit eval tests |
| Health explain | `data/evaluation/health_explain_cases.jsonl` | Unit |
| Reject reason | `tests/unit/test_draft_reject_feedback.py` | Unit |
| RAG | optional skip if index empty | Not required for MVP |

## 5. Happy-path checklist (operator)

See [demo-checklist.md](demo-checklist.md).

## 6. MVP blocker register

| ID | Issue | Decision |
|----|-------|----------|
| B1 | SMTP plaintext on Save | **Fixed in MVP** — never write password to JSON |
| Alerts default | Email channel was `enabled: true` | **Fixed** — default OFF |
| A3 alias catalog | 33 aliases confuse operators | **Post-MVP** unless demo blocked |
| A4 mission_mode auto | Manual mode OK for demo | **Post-MVP** |
| Login chrome | Outline Login button | **Fixed** — local dialog QSS |
| B2–B4 | main extract, /v1, Linux | **Post-MVP** (Phase 4) |

## 7. Phase 4 — Engineering debt (deferred)

Do **not** block MVP on these. Revisit when:

- **B2 `main.py` extract** — when merge risk / crash density rises; slice by mixin, test after each slice.
- **B3 Desktop `/v1`** — when external clients need JWT; keep legacy until 1–2 FastAPI tests green.
- **B4 Linux/Docker** — when ops asks for headless agent API; PyQt stays Windows-first.

Owner: engineering. Trigger: deployment requirement or maintainability incident.
