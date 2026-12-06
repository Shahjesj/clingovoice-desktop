"""Tests for audio helpers (synthetic audio, no model needed)."""

import numpy as np
import pytest

from clingovoice.audio import is_silent, rms, wav_info, wav_to_mp3, write_wav


def _sine(seconds=1.0, sr=24000, freq=440.0, amp=0.5):
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_write_and_read_wav(tmp_path):
    path = tmp_path / "tone.wav"
    write_wav(path, _sine(), 24000)
    info = wav_info(path)
    assert info["duration"] == pytest.approx(1.0, abs=0.01)
    assert info["sample_rate"] == 24000
    assert info["channels"] == 1


def test_rms_of_sine_and_silence():
    assert rms(_sine(amp=0.5)) == pytest.approx(0.5 / np.sqrt(2), rel=0.05)
    assert rms(np.zeros(1000, dtype=np.float32)) == 0.0


def test_is_silent():
    assert is_silent(np.zeros(1000, dtype=np.float32))
    assert not is_silent(_sine())


def test_mp3_without_ffmpeg(monkeypatch, tmp_path):
    # Simulate a machine without ffmpeg.
    import clingovoice.audio as A

    monkeypatch.setattr(A.shutil, "which", lambda _: None)
    wav = tmp_path / "tone.wav"
    write_wav(wav, _sine(0.2), 24000)
    with pytest.raises(RuntimeError, match="ffmpeg"):
        wav_to_mp3(wav)
