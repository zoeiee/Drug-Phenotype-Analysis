#!/bin/bash
set -e
cd "$(dirname "$0")"
if curl -fsS --max-time 2 http://127.0.0.1:8021/api/overview 2>/dev/null | grep -q '"analysis_fields"'; then
  echo 'PhenoAtlas is running at http://127.0.0.1:8021/'
  exit 0
fi
if [ ! -x .venv/bin/python ] || [ ! -f frontend/dist/index.html ] || [ ! -f outputs/metrics.csv ]; then
  echo 'Setup or results are missing. See README.md for reproduction commands.'
  exit 1
fi
exec .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8021
