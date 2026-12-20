# SDA MVP — 15-minute demo checklist

**Goal:** Prove live monitor happy-path (+ optional agent Reject reason).  
**Machine:** Windows, repo root, Python 3.10–3.13 venv.

## Prep (once)

- [ ] `.\run.bat` starts; login works (solid blue **Login**, grey **Cancel**).
- [ ] Live feed available (e.g. Data-generator → `sda_live.csv` folder) **or** sample CSV folder.
- [ ] At least one custom tab with trained models (or Train All during demo).

## Script

1. [ ] Launch `.\run.bat` → sign in.
2. [ ] Open target monitoring tab (or create tab → set data folder).
3. [ ] Confirm **Email alerts** unchecked (egress OFF).
4. [ ] **Train All** (if needed) → wait until models show trained.
5. [ ] **Start Monitoring** → status leaves Inactive.
6. [ ] Read **Health Status**: State + Why + Fusion vs Threshold.
7. [ ] Open Health Trend (optional): Fusion / Threshold / Drift lines update.
8. [ ] *(Optional agent)* Home → Pending Agent Drafts: Reject one draft → enter **Reject reason** → confirm draft gone.
9. [ ] *(Optional)* Within a short wait, same tab should not immediately re-spam the same alert draft.

## Pass / fail

| Check | Pass means |
|-------|------------|
| Monitor | Healthy or Warning/Critical with readable Why |
| No surprise egress | Email/webhook/PagerDuty not used unless you enabled them |
| Reject reason | Reason saved; status bar / audit reflects reject |

## Fail → stop demo, note

- Crash on Edit Config / Start Monitoring  
- Empty Why / confusing 0/N vs fusion without sentence  
- Agent draft Approve runs unexpected mutation without confirmation UI  
