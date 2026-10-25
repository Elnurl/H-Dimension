# Local crypto material

This directory is created at runtime. It is **not** a place to store project secrets in git.

| File | Purpose |
| --- | --- |
| `encryption_key.bin` | Machine-local AES-style key for `data/users.json`. Generated on first launch. |
| `.gitkeep` | Keeps the empty folder in version control. |

Rules:

- `keys/*` is gitignored except this README and `.gitkeep`.
- Do not copy `encryption_key.bin` into the repo, tickets, or screenshots.
- Deleting the key makes existing encrypted user records unreadable; rotate only with a planned user-db rebuild.
- SMTP passwords are **not** stored here. Prefer OS keyring or `MONITOR_SMTP_PASSWORD`.
