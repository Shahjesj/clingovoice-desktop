"""Tests for voice previews (cached short samples per voice)."""

import numpy as np
import pytest

from clingovoice.audio import is_silent, rms, wav_info
from clingovoice.engine import SAMPLE_RATE
from clingovoice.preview import (
    bundled_preview_path,
    get_preview,
    preview_cache_dir,
    preview_path,
    preview_text_for_lang,
)
from clingovoice.voices import VOICES


def test_preview_text_per_language():
    en = preview_text_for_lang("en-us")
    assert "preview of this voice" in en
    assert len(en.split()) >= 15
    hi = preview_text_for_lang("hi")
    assert hi != en
    assert any("\u0900" <= ch <= "\u097f" for ch in hi), "Hindi text expected"
    # Unknown language falls back to English.
    assert preview_text_for_lang("xx") == en
    assert preview_text_for_lang(None) == en


def test_preview_cache_path():
    path = preview_path("af_bella")
    assert path.name == "af_bella.wav"
    assert path.parent == preview_cache_dir()
    assert str(preview_cache_dir()).endswith("previews")


class _StubEngine:
    """Fake engine that records calls and returns 1 s of tone."""

    def __init__(self):
        self.calls = []

    def synthesize(self, text, voice, lang=None, **_kw):
        self.calls.append((text, voice, lang))
        # 3 s of tone — long enough to pass the cache-validity check (>=2 s).
        t = np.linspace(0, 3, 3 * SAMPLE_RATE, dtype=np.float32)
        return (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), SAMPLE_RATE


def test_preview_caching_reuses_file(tmp_path):
    # Use an unbundled voice id so the fallback path is exercised.
    stub = _StubEngine()
    cache = tmp_path / "previews"
    first = get_preview(stub, "xx_test", lang="en-us", cache_dir=cache)
    assert first.exists()
    assert len(stub.calls) == 1
    assert "preview of this voice" in stub.calls[0][0]
    # Second call must reuse the cache — no second synthesis.
    second = get_preview(stub, "xx_test", lang="en-us", cache_dir=cache)
    assert second == first
    assert len(stub.calls) == 1
    info = wav_info(first)
    assert 0.5 <= info["duration"] <= 15.0
    assert not is_silent(np.asarray(__import__("soundfile").read(str(first))[0]))


def test_bundled_previews_exist_for_all_15_voices():
    """All 15 curated voices ship a pre-installed preview WAV."""
    assert len(VOICES) == 15
    for voice in VOICES:
        path = bundled_preview_path(voice.id)
        assert path.exists(), f"missing bundled preview for {voice.id}"
        info = wav_info(path)
        # Previews are ~5–9 s; Japanese Kokoro runs slow, ~10 s.
        assert 3.0 <= info["duration"] <= 12.0, f"{voice.id}: {info}"
        assert info["sample_rate"] == 24000
        import soundfile as sf

        samples, _sr = sf.read(str(path), dtype="float32")
        assert rms(samples) > 0.01, f"{voice.id} preview is silent"


class _NoGenerateEngine:
    """Engine that fails if synthesis is attempted — bundled previews
    must never generate live."""

    def synthesize(self, *args, **kwargs):
        raise AssertionError("bundled preview must not generate live")


def test_get_preview_uses_bundled_without_generating(tmp_path):
    engine = _NoGenerateEngine()
    for voice in ("af_heart", "af_bella", "hf_alpha"):
        path = get_preview(engine, voice, cache_dir=tmp_path / "cache")
        assert path == bundled_preview_path(voice)
        assert path.exists()


def test_preview_hindi_text_used_for_hindi_voice(tmp_path):
    # Unbundled Hindi voice id, so the fallback generation path is used.
    stub = _StubEngine()
    get_preview(stub, "hf_beta", lang="hi", cache_dir=tmp_path / "p")
    assert any("\u0900" <= ch <= "\u097f" for ch in stub.calls[0][0])


@pytest.fixture(scope="module")
def engine():
    from clingovoice.engine import TTSEngine

    return TTSEngine()


def test_real_preview_wavs_for_two_voices(engine, tmp_path):
    """Real Kokoro previews for af_heart + af_bella: 3–10 s, non-silent."""
    for voice, lang in (("af_heart", "en-us"), ("af_bella", "en-us")):
        path = get_preview(engine, voice, lang=lang,
                           cache_dir=tmp_path / "previews")
        assert path.exists()
        info = wav_info(path)
        assert 3.0 <= info["duration"] <= 10.0, f"{voice}: {info}"
        assert info["sample_rate"] == 24000
        import soundfile as sf

        samples, _sr = sf.read(str(path), dtype="float32")
        assert rms(samples) > 0.01
        assert not is_silent(samples)


def test_cli_preview_flag_parses():
    from clingovoice.cli import build_parser

    args = build_parser().parse_args(["--preview-voice", "af_bella"])
    assert args.preview_voice == "af_bella"
    args = build_parser().parse_args(
        ["--preview-voice", "hf_alpha", "--output", "x.wav"])
    assert args.output == "x.wav"
