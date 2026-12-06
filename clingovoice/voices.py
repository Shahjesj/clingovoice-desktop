"""Voice catalogue for ClingoVoice.

Kokoro-82M ships 54 voices. We curate 15 of the best across 5 languages
so the dropdown stays usable; the full list is still available through
``TTSEngine.voices()`` and ``--list-voices``.

Voice id prefixes (Kokoro naming): a = American, b = British,
e = Spanish, f = French, h = Hindi, i = Italian, j = Japanese,
p = Brazilian Portuguese, z = Mandarin. Second letter: f = female,
m = male.
"""

from dataclasses import dataclass

# Kokoro language codes accepted by kokoro-onnx.
LANG_CODES = {
    "en-us": "English (US)",
    "en-gb": "English (UK)",
    "es": "Spanish",
    "fr": "French",
    "hi": "Hindi",
    "it": "Italian",
    "ja": "Japanese",
    "pt-br": "Portuguese (Brazil)",
    "zh": "Mandarin",
}

LANGUAGES = LANG_CODES  # alias, nicer name for the GUI

# lang code -> kokoro-onnx lang argument
KOKORO_LANG = {code: code for code in LANG_CODES}


@dataclass(frozen=True)
class Voice:
    """One curated voice."""

    id: str          # Kokoro voice id, e.g. "af_heart"
    name: str        # friendly name shown in the UI
    gender: str      # "Female" / "Male"
    accent: str      # e.g. "American", "British", "Hindi"
    lang: str        # kokoro lang code, e.g. "en-us"

    @property
    def label(self) -> str:
        return f"{self.name} — {self.gender}, {self.accent}"


VOICES = [
    Voice("af_heart", "Heart", "Female", "American", "en-us"),
    Voice("af_bella", "Bella", "Female", "American", "en-us"),
    Voice("af_sarah", "Sarah", "Female", "American", "en-us"),
    Voice("af_sky", "Sky", "Female", "American", "en-us"),
    Voice("am_adam", "Adam", "Male", "American", "en-us"),
    Voice("am_michael", "Michael", "Male", "American", "en-us"),
    Voice("am_eric", "Eric", "Male", "American", "en-us"),
    Voice("bf_emma", "Emma", "Female", "British", "en-gb"),
    Voice("bf_alice", "Alice", "Female", "British", "en-gb"),
    Voice("bm_george", "George", "Male", "British", "en-gb"),
    Voice("bm_lewis", "Lewis", "Male", "British", "en-gb"),
    Voice("hf_alpha", "Alpha", "Female", "Hindi", "hi"),
    Voice("hm_omega", "Omega", "Male", "Hindi", "hi"),
    Voice("jf_alpha", "Alpha", "Female", "Japanese", "ja"),
    Voice("zf_xiaoxiao", "Xiaoxiao", "Female", "Mandarin", "zh"),
]

DEFAULT_VOICE = "af_heart"

_BY_ID = {v.id: v for v in VOICES}


def get_voice(voice_id: str) -> Voice:
    """Return the curated Voice for an id, or raise ValueError."""
    try:
        return _BY_ID[voice_id]
    except KeyError:
        raise ValueError(
            f"Unknown voice {voice_id!r}. Run with --list-voices to see all voices."
        ) from None


def voices_for_lang(lang: str) -> list[Voice]:
    """Curated voices for a language code ('' returns all)."""
    if not lang:
        return list(VOICES)
    return [v for v in VOICES if v.lang == lang]


def voice_lang(voice_id: str) -> str:
    """Kokoro lang code for a voice id, derived from its prefix.

    Works for curated voices and for any of the 54 raw Kokoro voices.
    """
    if voice_id in _BY_ID:
        return _BY_ID[voice_id].lang
    prefix = voice_id[0] if voice_id else "a"
    return {
        "a": "en-us",
        "b": "en-gb",
        "e": "es",
        "f": "fr",
        "h": "hi",
        "i": "it",
        "j": "ja",
        "p": "pt-br",
        "z": "zh",
    }.get(prefix, "en-us")
