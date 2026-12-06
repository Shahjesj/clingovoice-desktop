"""Real-generation tests (load the Kokoro model once per session).

These are the slow tests — model load ~10s + generation a few seconds.
They prove the app generates REAL, non-silent audio, not fixtures.
"""

import numpy as np
import pytest

from clingovoice.audio import is_silent, rms, wav_info, write_wav
from clingovoice.engine import TTSEngine, pitch_shift


@pytest.fixture(scope="module")
def engine():
    return TTSEngine()


def test_engine_lists_all_kokoro_voices(engine):
    voices = engine.voices()
    assert len(voices) >= 50
    assert "af_heart" in voices
    assert "hf_alpha" in voices


def test_synthesize_real_audio(engine, tmp_path):
    samples, sr = engine.synthesize(
        "Hello, this is ClingoVoice, a free desktop text to speech app.",
        voice="af_heart", speed=1.0,
    )
    assert sr == 24000
    assert len(samples) > sr  # more than 1 second of audio
    assert not is_silent(samples)
    assert rms(samples) > 0.01
    wav = tmp_path / "real.wav"
    write_wav(wav, samples, sr)
    info = wav_info(wav)
    assert info["duration"] == pytest.approx(len(samples) / sr, abs=0.05)


def test_synthesize_hindi_voice(engine):
    samples, sr = engine.synthesize(
        "नमस्ते, यह क्लिंगोवॉइस है।", voice="hf_alpha", lang="hi")
    assert len(samples) > 0
    assert not is_silent(samples)


def test_synthesize_empty_text_raises(engine):
    with pytest.raises(ValueError):
        engine.synthesize("   ")


def test_synthesize_bad_speed_raises(engine):
    with pytest.raises(ValueError):
        engine.synthesize("hello", speed=5.0)


def test_pitch_shift_preserves_length_and_changes_audio():
    x = np.sin(2 * np.pi * 440 * np.linspace(0, 1, 24000)).astype(np.float32)
    shifted = pitch_shift(x, 12)  # +1 octave
    assert len(shifted) == len(x)
    assert not np.allclose(shifted, x)
    assert np.allclose(pitch_shift(x, 0), x)
