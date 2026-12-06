"""Settings + generation history (plain JSON, no registry, no cloud)."""

import json
from datetime import datetime
from pathlib import Path

from .voices import DEFAULT_VOICE

DEFAULTS = {
    "voice": DEFAULT_VOICE,
    "language": "en-us",
    "speed": 1.0,
    "pitch": 0.0,
    "volume": 0.8,
    "output_dir": str(Path.home() / "ClingoVoice"),
    "output_format": "wav",
}


def config_dir() -> Path:
    return Path.home() / ".clingovoice"


def settings_path() -> Path:
    return config_dir() / "settings.json"


def history_path() -> Path:
    return config_dir() / "history.json"


def load_settings() -> dict:
    """Load settings, falling back to defaults for missing/bad values."""
    settings = dict(DEFAULTS)
    try:
        stored = json.loads(settings_path().read_text(encoding="utf-8"))
        if isinstance(stored, dict):
            for key, value in stored.items():
                if key in DEFAULTS:
                    settings[key] = value
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    # Clamp numeric settings into their valid ranges.
    settings["speed"] = min(2.0, max(0.5, float(settings.get("speed", 1.0))))
    settings["pitch"] = min(12.0, max(-12.0, float(settings.get("pitch", 0.0))))
    settings["volume"] = min(1.5, max(0.0, float(settings.get("volume", 0.8))))
    return settings


def save_settings(settings: dict) -> Path:
    """Save settings (only known keys) and return the file path."""
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: settings[k] for k in DEFAULTS if k in settings}
    path.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    return path


def load_history(limit: int = 50) -> list[dict]:
    try:
        items = json.loads(history_path().read_text(encoding="utf-8"))
        return items[-limit:] if isinstance(items, list) else []
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []


def add_history(file_path: str, text: str, voice: str, speed: float) -> dict:
    """Append one generation to history and return the entry."""
    entry = {
        "file": str(file_path),
        "text": (text or "")[:120],
        "voice": voice,
        "speed": speed,
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    items = load_history(limit=200)
    items.append(entry)
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items[-200:], indent=2), encoding="utf-8")
    return entry
