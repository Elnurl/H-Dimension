# SDA v4.0 — MVP Definition

**Status:** Scope frozen for MVP landing (SE plan defaults).  
**Job to be done:** Operator completes a live monitoring cycle without a developer.

## Success criteria (MVP done when)

1. Operator can: open SDA → sign in → open/create a tab → point at live/folder CSV → Train → Start monitoring → read Health / Fusion / Why.
2. Optional thin agent slice: Dashboard shows a pending draft → Approve or Reject (with Reject reason) without crashing.
3. Demo runs in ≤15 minutes on a single Windows desktop (see [demo-checklist.md](demo-checklist.md)).
4. Leadership claims match code: processing is local/loopback by default; **optional** email/webhook/PagerDuty can egress only when explicitly enabled.

## In scope

| Area | What |
|------|------|
| Live monitor path | Folder/CSV feed, custom tab, train, start, health explain |
| Human gate | Propose → Approve / Reject (+ Reject reason persistence) |
| Trust defaults | Alert channels **OFF** by default; tab email alerts OFF |
| Evidence (thin) | Intent + tool-sequence eval; CI intent suite |
| Docs | This file, SE audit, demo checklist |

## Out of scope / non-goals (post-MVP)

- A3 full alias catalog UX (unless it blocks wrong-model propose in demo)
- A4 automatic mission_mode from CSV
- B2 full `main.py` extraction
- B3 desktop JWT `/v1` cutover
- B4 Linux/Docker as primary runtime
- Fine-tuning models from Reject reason (feedback is stored + used as constraint, not ML train)
- Multi-site fleet / cloud SaaS

## Deploy assumption

- **Primary:** Windows desktop, offline-capable after venv + Ollama models provisioned.
- **Egress:** Disabled unless operator enables email (tab + SMTP) or alert routing channels (webhook/PagerDuty).
- Agent API / Ollama: `127.0.0.1` only.

## Egress policy (MVP)

| Channel | Default | When data can leave the machine |
|---------|---------|----------------------------------|
| Agent API | Loopback | Never (local only) |
| Ollama | Loopback | Never (local only) |
| Tab email alerts | OFF | SMTP send when tab enables alerts + SMTP configured |
| Alert routing email | OFF | When channel enabled in `alert_routing_config` |
| Webhook / PagerDuty | OFF | When channel enabled + URL/key set |

## Reject reason (honest claim)

Reject reason is implemented: stored on draft resolve, audited, injected into agent prompt, and used to suppress repeat proactive drafts (~48h). MVP marketing may cite it only after the demo checklist smoke passes.

## Cut order if time-boxed

1. Happy-path monitor (must)  
2. Trust defaults + SMTP wipe (must)  
3. Thin eval/CI (must)  
4. Agent Reject reason smoke (should)  
5. Everything in non-goals (later)
