#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

pick_python() {
  if [ -x ".venv/bin/python" ]; then
    echo ".venv/bin/python"
    return 0
  fi
  local cmd ver minor
  for cmd in python3.12 python3.11 python3.10 python3; do
    if command -v "$cmd" >/dev/null 2>&1; then
      ver="$("$cmd" -c 'import sys; print("%d.%d" % (sys.version_info[0], sys.version_info[1]))')"
      minor="${ver#3.}"
      if [ "$ver" != "${ver#3.}" ] && [ "$minor" -ge 10 ] && [ "$minor" -lt 14 ]; then
        echo "$cmd"
        return 0
      fi
    fi
  done
  return 1
}

if ! PY="$(pick_python)"; then
  echo "SDA needs Python 3.10–3.13 (3.14 wheels are not ready)."
  echo "Create a venv: python3.10 -m venv .venv && .venv/bin/pip install -r requirements.txt"
  exit 1
fi

exec "$PY" main.py "$@"
