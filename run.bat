@echo off
REM ClingoVoice launcher (Windows). Creates a venv on first run,
REM installs dependencies, then opens the GUI.
cd /d %~dp0
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install --upgrade pip -q
  .venv\Scripts\pip install -r requirements.txt
)
.venv\Scripts\python -m clingovoice %*
