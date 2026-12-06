"""Voice previews for ClingoVoice.

Lets people hear a voice *before* selecting it: a short (~5-8 s)
sample sentence, pre-generated at build time and BUNDLED with the
app in ``clingovoice/previews/<voice_id>.wav``.

Pressing Preview therefore plays instantly from that local file,
with zero generation delay and no model needed for the preview
itself. Only a voice with NO bundled preview falls back to
generating once and caching it in
``~/.cache/clingovoice/previews/<voice_id>.wav``.
"""

import sys
from pathlib import Path

import numpy as np

from .audio import rms, wav_info, write_wav
from .engine import SAMPLE_RATE

PREVIEW_TEXTS = {
    "en-us": (
        "Hello, this is a preview of this voice. I can read your books, "
        "scripts and notes out loud, clearly and naturally."
    ),
    "en-gb": (
        "Hello, this is a preview of this voice. I can read your books, "
        "scripts and notes out loud, clearly and naturally."
    ),
    "hi": "नमस्ते, यह इस आवाज़ का पूर्वावलोकन है। मैं आपकी किताबें और कहानियाँ साफ़ और स्वाभाविक आवाज़ में सुना सकता हूँ।",
    "ja": "こんにちは、この声のプレビューです。",
    "zh": "你好，这是这个声音的试听。我可以为你朗读书籍和笔记。",
    "es": "Hola, esta es una vista previa de esta voz. Puedo leer tus libros y guiones en voz alta, con claridad y naturalidad.",
    "fr": "Bonjour, voici un aperçu de cette voix. Je peux lire vos livres et vos scripts à voix haute, clairement et naturellement.",
    "it": "Ciao, questa è un'anteprima di questa voce. Posso leggere i tuoi libri e i tuoi testi ad alta voce, in modo chiaro e naturale.",
    "pt-br": "Olá, esta é uma prévia desta voz. Posso ler seus livros e roteiros em voz alta, com clareza e naturalidade.",
}

DEFAULT_PREVIEW_TEXT = PREVIEW_TEXTS["en-us"]


def preview_text_for_lang(lang: str | None) -> str:
    """Short sample sentence for a language; English fallback."""
    return PREVIEW_TEXTS.get(lang or "", DEFAULT_PREVIEW_TEXT)


def bundled_preview_dir() -> Path:
    """Pre-installed previews shipped with the app.

    In a PyInstaller bundle they live under the frozen _MEIPASS dir;
    in a normal install they are clingovoice/previews/ next to this file.
    """
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "clingovoice" / "previews"  # noqa: SLF001
    return Path(__file__).resolve().parent / "previews"


def bundled_preview_path(voice_id: str) -> Path:
    return bundled_preview_dir() / f"{voice_id}.wav"


def preview_cache_dir() -> Path:
    return Path.home() / ".cache" / "clingovoice" / "previews"


def preview_path(voice_id: str, cache_dir: Path | None = None) -> Path:
    """Cached preview file for a voice (one file per voice id)."""
    return (cache_dir or preview_cache_dir()) / f"{voice_id}.wav"


def _cached_preview_is_valid(path: Path) -> bool:
    """A cached preview is reusable if it is a real, non-silent WAV
    of preview length (2–15 s)."""
    try:
        info = wav_info(path)
    except Exception:
        return False
    if not 2.0 <= info["duration"] <= 15.0:
        return False
    try:
        import soundfile as sf

        samples, _sr = sf.read(str(path), dtype="float32")
    except Exception:
        return False
    return rms(np.asarray(samples, dtype=np.float32)) > 0.01


def get_preview(engine, voice: str, lang: str | None = None,
                cache_dir: Path | None = None) -> Path:
    """Return the preview WAV for a voice.

    1. Bundled pre-installed preview (``clingovoice/previews/``) —
       instant, no generation, no engine call.
    2. Cached fallback (``~/.cache/...``) if a previous generation
       exists and is valid.
    3. Otherwise generate once with ``engine`` and cache it (only for
       voices with no bundled preview). ``engine`` needs a
       ``synthesize(text, voice, lang)`` method (TTSEngine, or a stub
       in tests)."""
    bundled = bundled_preview_path(voice)
    if bundled.exists() and _cached_preview_is_valid(bundled):
        return bundled
    path = preview_path(voice, cache_dir)
    if path.exists() and _cached_preview_is_valid(path):
        return path
    text = preview_text_for_lang(lang)
    samples, sr = engine.synthesize(text, voice=voice, lang=lang or "en-us")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_wav(path, samples, sr)
    return path


def preview_duration(path: Path) -> float:
    return wav_info(path)["duration"]
