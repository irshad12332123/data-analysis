#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$project_root/backend/.venv/bin/python"
if [[ ! -x "$python_bin" ]]; then
  echo "Backend virtualenv missing. Run the backend setup steps in README.md first." >&2
  exit 1
fi

(
  cd "$project_root/backend"
  exec "$python_bin" -m flask --app app run --host 127.0.0.1 --port 5000
) &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' EXIT INT TERM

status=""
for _ in {1..30}; do
  if ! kill -0 "$api_pid" 2>/dev/null; then
    wait "$api_pid" || true
    echo "Flask could not start. Check whether port 5000 is already in use." >&2
    exit 1
  fi
  status="$(curl -s -o /dev/null -w '%{http_code}' --max-time 1 http://127.0.0.1:5000/api/me || true)"
  if [[ "$status" == "401" ]]; then break; fi
  sleep 0.2
done
if [[ "$status" != "401" ]]; then
  echo "Expected the current Flask API at port 5000 (/api/me should return 401, got $status)." >&2
  exit 1
fi

cd "$project_root/frontend"
npm run dev:web
