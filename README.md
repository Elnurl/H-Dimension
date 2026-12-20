# dimension

PyQt desktop app for satellite / industrial telemetry: custom monitoring tabs, anomaly detection, fleet dashboard, and a **loopback** SatOps agent (tools + RAG + human Approve).

## Isolation model (not a sealed air-gap appliance)

Agent API and Ollama bind to **`127.0.0.1`** (loopback). Core monitoring stays on the desktop.

**Optional egress** (default OFF for MVP): tab email alerts (SMTP), alert-routing webhook, and PagerDuty can send summaries off-box when an operator enables them. See [docs/MVP-definition.md](docs/MVP-definition.md).

That is different from “never used the internet”:

- First-time setup may download Python packages and, optionally, `ollama pull nomic-embed-text`.
- After models and wheels are on disk, the desktop can run disconnected (with alerts left OFF).
- To stay offline from day one, copy the venv, Ollama models, and `data/knowledge_index/` from a provisioning machine.

## MVP docs

- [docs/MVP-definition.md](docs/MVP-definition.md) — in/out, success criteria, egress policy
- [docs/SE-audit.md](docs/SE-audit.md) — trust boundary + residual risks
- [docs/demo-checklist.md](docs/demo-checklist.md) — 15-minute operator demo

## License

MIT License — see [LICENSE](LICENSE).

## Instrumentation Agent (Phase 0–4)

Local loopback API + Dashboard Agent Assistant with tool chains + RAG.

- Binds only to `127.0.0.1`
- Snapshots, monitor loop, chat, function calling, `propose_*` + Approve/Reject, dual RAG, graph memory
- Preferred HTTP API: JWT `/v1/*` (see `/health` → `preferred_api`)
- Legacy `/tabs` and `/agent/*` stay for the current desktop shell and return a `Deprecation` header. New clients should use `/v1`.
- RAG: put PDF/MD under `data/knowledge/`, then ingest (needs a local embedding model already pulled):

  ```powershell
  ollama pull nomic-embed-text
  py -3.10 -m app.agent.rag.ingest
  ```

  Or Home → Agent Assistant → **Rebuild Knowledge**. Index: `data/knowledge_index/rag.sqlite`
- Direct train / email / config apply stay blocked without human approval

```powershell
Invoke-RestMethod http://127.0.0.1:8765/v1/health
```

## Python version

Supported: **3.10–3.13**. **3.14 is not supported** (PyQt/pandas wheels). Prefer a venv so the system default (3.14, 3.12, …) cannot launch the app.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

```bash
python3.10 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`pyproject.toml` pins `requires-python = ">=3.10,<3.14"`.

## Run

Windows:

```powershell
.\run.bat
```

Linux / macOS:

```bash
chmod +x run.sh
./run.sh
```

Launchers use `.venv` when present, otherwise a 3.10–3.13 interpreter.

## Setup

```powershell
copy data\email_config.example.json data\email_config.json
```

Do not commit `data/email_config.json`, `data/users.json`, or `keys/encryption_key.bin`.

SMTP password order: `MONITOR_SMTP_PASSWORD` → OS keyring (Administration → Email → Save) → legacy plaintext field in the local JSON. New saves keep the password out of the file when keyring works.

`keys/` holds only the machine-local user-db key. See `keys/README.md`.

## Layout

Most new work lives under `app/` (agent, models, ingest, monitoring, UI shells). `main.py` is still the remaining desktop monolith (~16k lines) and is being extracted in slices — do not add new features there if an `app/` module already owns the domain.

## Tests / CI

```powershell
py -3.10 -m pytest tests/unit -q
```

GitHub Actions runs the same unit suite on Python 3.10 (live ML detector script skipped). GUI / full RAG e2e is still manual.

## Secrets on disk

| Path | Git | Notes |
| --- | --- | --- |
| `data/email_config.json` | ignored | Password redacted on save when keyring is available |
| `data/users.json` | ignored | Encrypted with `keys/encryption_key.bin` |
| `keys/encryption_key.bin` | ignored | Local only |
| `data/email_config.example.json` | tracked | Placeholders only |
