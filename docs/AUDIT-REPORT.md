# SDA v4.0 — Systems Engineering Audit Report

| Field | Value |
|-------|--------|
| Product | SDA v4.0 (Smart Telemetry Data Monitoring) |
| Scope | MVP landing (operator happy-path + trust + thin evidence) |
| Role | Systems Engineering audit + remediation |
| Date | 2026-12-12 |
| Runtime assumption | Single Windows desktop; alerts OFF by default |
| Related docs | [MVP-definition.md](MVP-definition.md), [SE-audit.md](SE-audit.md), [demo-checklist.md](demo-checklist.md), [TODO-hardening.md](TODO-hardening.md) |

---

## 1. Executive summary

SDA is past “prototype sprawl” and was audited against an MVP bar: **one operator can complete a live monitoring cycle without a developer**, with honest security/egress claims and a thin automated evidence gate.

**Verdict:** MVP scope is **defined and partially hardened**. Core monitoring path is demo-ready; leadership wording must distinguish **loopback processing** from **optional alert egress**. Full engineering debt (`main.py` extract, desktop `/v1`, Linux) remains **post-MVP**.

---

## 2. What was done in this landing

### 2.1 Scope freeze (documentation)

| Artefact | Purpose |
|----------|---------|
| `docs/MVP-definition.md` | In / out / non-goals, success criteria, egress policy |
| `docs/SE-audit.md` | Layered audit notes + residual risks + Phase 4 deferral |
| `docs/demo-checklist.md` | ≤15 min operator demo script |
| `docs/AUDIT-REPORT.md` | This report (handoff for leadership / SE) |
| `README.md` | Isolation text corrected (optional egress, default OFF) |
| `docs/TODO-hardening.md` | B1/C2/C4/MVP items marked done; B2–B4 post-MVP |

### 2.2 Trust / egress remediation

| Finding | Before | After |
|---------|--------|--------|
| Alert routing email channel | Default `enabled: true` | Default **`false`** (`app/alerts/policy.py`, `config/alert_routing_config.json`) |
| Tab email alerts | OFF by default, no egress warning | OFF + **tooltip/hint**: SMTP can leave the PC |
| SMTP password on Save | Could fall back to plaintext in JSON if keyring failed | **Never writes** password to JSON; keyring or `MONITOR_SMTP_PASSWORD` |
| Leadership claim “telemetry never leaves” | Overstated | Corrected: loopback for agent/Ollama; optional email/webhook/PagerDuty |

### 2.3 Evidence / CI

| Gate | Result |
|------|--------|
| Intent eval (`intent_cases.jsonl`) | 11 pass / 0 fail |
| Tool-sequence eval (`tool_sequence_cases.jsonl`) | 8 pass / 0 fail (new C2 thin suite) |
| CI | Runs `--suite intent` and `--suite tool_sequence` on PR |
| Reject reason unit smoke | `tests/unit/test_draft_reject_feedback.py` (already present; retained as MVP evidence) |
| SMTP wipe unit | `test_save_never_writes_plaintext_password_when_keyring_fails` |
| Alert defaults unit | `tests/unit/test_alert_routing_defaults.py` |

### 2.4 Operator surface (MVP blockers)

| Item | Status |
|------|--------|
| Login chrome (solid blue Login / grey Cancel) | Fixed earlier; local dialog QSS (does not depend on main theme) |
| Happy-path checklist | Documented in `demo-checklist.md` |
| A3 alias catalog (33 aliases) | **Deferred** — not MVP blocker unless demo fails |
| A4 auto mission_mode from CSV | **Deferred** |

### 2.5 Explicitly not done (post-MVP / Phase 4)

- Large `main.py` extraction (B2)
- Desktop JWT `/v1` cutover (B3)
- Linux/Docker as primary runtime (B4)
- Anomaly golden windows suite (C3) — thin post-MVP
- Model fine-tune from Reject reason (not in scope; feedback is constraint/prompt, not training)

---

## 3. System under audit (architecture snapshot)

```text
[CSV / generator folder]
        │
        ▼
[Custom monitoring tab] ── train ──► [models]
        │
        ▼ Start monitoring
[Fusion / Threshold / Drift / Why]
        │
        ├── local UI + activity log
        │
        └── optional: Propose drafts ──► Approve / Reject(+reason)
                    Agent API 127.0.0.1:8765 (+ Ollama loopback)

Optional egress (OFF by default):
  Tab SMTP email | Alert routing email | Webhook | PagerDuty
```

---

## 4. Findings by layer

### 4.1 Mission / ops

| ID | Finding | Severity | Disposition |
|----|---------|----------|-------------|
| M1 | MVP job is clear: live monitor path (+ thin agent Approve/Reject) | Info | Accepted |
| M2 | Old tab titles may be messy | Low | Operator rename; not blocking demo |
| M3 | A3/A4 improve UX but not required for first demo | Low | Post-MVP |

### 4.2 Runtime

| ID | Finding | Severity | Disposition |
|----|---------|----------|-------------|
| R1 | Agent + observability are loopback-bound | Info | Accept |
| R2 | Live feed is external (generator/folder) — ops responsibility | Info | Documented in demo checklist |
| R3 | RAG depends on local index; optional for MVP | Low | Skip in CI if empty |

### 4.3 Trust / security

| ID | Finding | Severity | Disposition |
|----|---------|----------|-------------|
| T1 | Silent email channel default ON was misleading for “local” story | High | **Fixed** — default OFF |
| T2 | SMTP password could remain on disk when keyring fails | Medium | **Fixed** — wipe on Save |
| T3 | Operator can still enable egress | Medium | Residual — policy + UI warning |
| T4 | Mutations require Approve | High (controlled) | Accept with Propose→Approve |
| T5 | Reject reason exists in code (store + prompt + suppress) | Info | Claim only after demo smoke |

### 4.4 Evidence

| ID | Finding | Severity | Disposition |
|----|---------|----------|-------------|
| E1 | Intent regression suite exists | Info | CI gated |
| E2 | Tool-sequence (intent→tools) was missing | Medium | **Added** + CI |
| E3 | Anomaly golden windows not in MVP | Low | Post-MVP C3 |

---

## 5. Residual risks (accept for MVP)

1. Operator enables SMTP/webhook/PagerDuty → summaries leave the machine.  
2. Legacy `email_config.json` may still contain an old plaintext password until next Save.  
3. LLM can still propose noisy drafts; human gate limits execution, not proposal volume.  
4. Reject reason is operational feedback, **not** automatic model retraining.  
5. `main.py` size / dual API surfaces remain maintainability debt (Phase 4).

---

## 6. MVP go / no-go checklist

| Criterion | Status |
|-----------|--------|
| Scope written (in/out) | Done |
| Egress defaults OFF + honest README | Done |
| SMTP plaintext wiped on Save | Done |
| Intent + tool-sequence CI gate | Done |
| Demo script available | Done |
| Manual 15-min demo executed on target PC | **Operator action** — run `docs/demo-checklist.md` |
| Reject reason shown in live demo | **Operator action** — optional step |

**SE recommendation:** Treat MVP as **conditionally ready**. Final go = demo checklist green on the briefing machine.

---

## 7. Recommended next actions (priority)

1. Run [demo-checklist.md](demo-checklist.md) once; fix any crash found.  
2. Before briefing: re-read claims — no absolute “never leaves the machine.”  
3. If aliases confuse the demo → pull A3 forward.  
4. Schedule Phase 4 only when maintainability or deployment forces it.

---

## 8. Sign-off block

| Role | Name | Date | Decision |
|------|------|------|----------|
| Systems / product owner | | | Approve MVP scope / Conditionally ready / Hold |
| Operator witness (demo) | | | Pass / Fail |
| Security note acknowledged | | | Egress optional, default OFF |

---

*End of audit report.*
