"""Tests for settings + history (uses a fake HOME so nothing is touched)."""

import json

import pytest

from clingovoice import settings as S


@pytest.fixture(autouse=True)
def fake_home(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


def test_defaults_load_when_no_file():
    s = S.load_settings()
    assert s["voice"] == "af_heart"
    assert s["speed"] == 1.0
    assert s["language"] == "en-us"


def test_save_and_load_round_trip():
    S.save_settings({"voice": "bf_emma", "language": "en-gb", "speed": 1.25,
                     "pitch": 2.0, "volume": 0.9, "output_dir": "/tmp/out",
                     "output_format": "wav"})
    loaded = S.load_settings()
    assert loaded["voice"] == "bf_emma"
    assert loaded["speed"] == 1.25
    assert loaded["pitch"] == 2.0


def test_unknown_keys_are_ignored():
    S.settings_path().parent.mkdir(parents=True, exist_ok=True)
    S.settings_path().write_text(json.dumps({"voice": "af_sky", "evil": 1}))
    assert S.load_settings()["voice"] == "af_sky"


def test_corrupt_settings_file_falls_back_to_defaults():
    S.settings_path().parent.mkdir(parents=True, exist_ok=True)
    S.settings_path().write_text("{not json")
    assert S.load_settings()["voice"] == "af_heart"


def test_speed_is_clamped():
    S.save_settings({"speed": 99.0, "pitch": -99.0, "volume": 5.0})
    loaded = S.load_settings()
    assert loaded["speed"] == 2.0
    assert loaded["pitch"] == -12.0
    assert loaded["volume"] == 1.5


def test_history_round_trip():
    assert S.load_history() == []
    S.add_history("/tmp/a.wav", "Hello world", "af_heart", 1.0)
    S.add_history("/tmp/b.wav", "Second clip", "bf_emma", 1.2)
    items = S.load_history()
    assert len(items) == 2
    assert items[0]["file"] == "/tmp/a.wav"
    assert items[1]["voice"] == "bf_emma"
