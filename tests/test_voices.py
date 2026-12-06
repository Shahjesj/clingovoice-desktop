"""Tests for the voice catalogue."""

import pytest

from clingovoice.voices import (
    DEFAULT_VOICE,
    VOICES,
    get_voice,
    voice_lang,
    voices_for_lang,
)


def test_at_least_eight_voices():
    assert len(VOICES) >= 8


def test_voices_cover_both_genders():
    genders = {v.gender for v in VOICES}
    assert genders == {"Female", "Male"}


def test_default_voice_exists():
    assert get_voice(DEFAULT_VOICE).id == DEFAULT_VOICE


def test_get_voice_unknown_raises():
    with pytest.raises(ValueError):
        get_voice("xx_nope")


def test_voice_lang_mapping():
    assert voice_lang("af_heart") == "en-us"
    assert voice_lang("bf_emma") == "en-gb"
    assert voice_lang("hf_alpha") == "hi"
    assert voice_lang("jf_alpha") == "ja"
    assert voice_lang("am_adam") == "en-us"


def test_voices_for_lang_filters():
    hindi = voices_for_lang("hi")
    assert len(hindi) == 2
    assert all(v.lang == "hi" for v in hindi)
    assert len(voices_for_lang("")) == len(VOICES)
    assert voices_for_lang("xx") == []


def test_voice_labels_unique():
    assert len({v.label for v in VOICES}) == len(VOICES)
