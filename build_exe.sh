#!/usr/bin/env bash
# Build a standalone ClingoVoice executable with PyInstaller.
# Output: dist/ClingoVoice (or ClingoVoice.exe on Windows).
# The Kokoro model (~338 MB) is NOT bundled — it downloads once on
# first run into ~/.cache/clingovoice/models, keeping the installer small.
# The 15 pre-installed voice previews (~5 MB) ARE bundled via
# clingovoice.spec, so Preview plays instantly with no generation.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip -q
  .venv/bin/pip install -r requirements.txt
fi
.venv/bin/pip install -q pyinstaller
.venv/bin/pyinstaller --noconfirm clingovoice.spec
echo "Done: dist/ClingoVoice"
