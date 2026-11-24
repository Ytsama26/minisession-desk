#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c "import flask, tzdata; from importlib.metadata import version; assert version('Flask') == '3.1.2'" >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r requirements.txt
fi
echo 'Open http://127.0.0.1:5000 in your browser once the server starts.'
echo 'Keep this terminal open throughout the demonstration.'
exec .venv/bin/python run.py
