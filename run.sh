#!/usr/bin/env bash
# ClingoVoice launcher (macOS / Linux). Creates a venv on first run,
# installs dependencies, then opens the GUI.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip -q
  .venv/bin/pip install -r requirements.txt
fi
exec .venv/bin/python -m clingovoice "$@"
