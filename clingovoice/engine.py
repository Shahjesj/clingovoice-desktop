"""Kokoro-ONNX TTS engine (local, offline after first download).

The model is Kokoro-82M — the same 82M-parameter neural TTS model that
ClingoHub runs in the browser with ONNX Runtime Web. Here it runs
natively on the desktop with onnxruntime, so there is no upload, no
queue and no per-request cost.

First run downloads two files (~338 MB total) from the official
kokoro-onnx GitHub release into the model directory and caches them;
after that the app works fully offline.
"""

import os
import urllib.request
from pathlib import Path

import numpy as np

from .chunking import split_text
from .voices import voice_lang

MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/"
    "download/model-files-v1.0/kokoro-v1.0.onnx"
)
VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/"
    "download/model-files-v1.0/voices-v1.0.bin"
)
MODEL_FILE = "kokoro-v1.0.onnx"
VOICES_FILE = "voices-v1.0.bin"
MODEL_SIZE_MB = 338  # approx. combined download size
SAMPLE_RATE = 24000

# Kokoro's phonemizer needs "cmn" for Mandarin — passing "zh" makes
# espeak raise "language zh is not supported". Map it here so Mandarin
# works everywhere (main generation and previews).
KOKORO_LANG_MAP = {"zh": "cmn"}


def default_model_dir() -> Path:
    """Where model files live.

    Priority: $CLINGOVOICE_MODEL_DIR, ./models next to the project
    (handy for development), then ~/.cache/clingovoice/models.
    """
    env = os.environ.get("CLINGOVOICE_MODEL_DIR")
    if env:
        return Path(env).expanduser()
    here = Path(__file__).resolve().parent.parent / "models"
    if (here / MODEL_FILE).exists():
        return here
    return Path.home() / ".cache" / "clingovoice" / "models"


def _download(url: str, dest: Path, progress_cb=None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".download")

    def hook(block_num, block_size, total_size):
        if progress_cb and total_size:
            progress_cb(min(block_num * block_size, total_size), total_size)

    urllib.request.urlretrieve(url, tmp, reporthook=hook if progress_cb else None)
    tmp.replace(dest)


def pitch_shift(samples: np.ndarray, semitones: float) -> np.ndarray:
    """Basic pitch shift (no time-stretch library needed).

    Resamples the audio to change its pitch, then stretches it back
    to the original length with linear interpolation, so duration
    stays (almost) the same. Quality is good for small shifts
    (±6 semitones); larger shifts sound more artificial — this is a
    simple offline effect, not a studio pitch corrector.
    """
    if not semitones:
        return samples
    factor = 2.0 ** (semitones / 12.0)
    n = len(samples)
    if n < 2:
        return samples
    # Step 1: resample -> pitch changes, length changes.
    pitched_len = max(2, int(n / factor))
    x_old = np.linspace(0, 1, n)
    x_new = np.linspace(0, 1, pitched_len)
    pitched = np.interp(x_new, x_old, samples)
    # Step 2: stretch back to the original length.
    x_back = np.linspace(0, 1, n)
    return np.interp(x_back, np.linspace(0, 1, pitched_len), pitched).astype(
        np.float32
    )


def apply_volume(samples: np.ndarray, volume: float) -> np.ndarray:
    """Apply volume gain (0.0–1.5) with clipping protection."""
    out = samples * float(volume)
    return np.clip(out, -1.0, 1.0).astype(np.float32)


class TTSEngine:
    """Lazy-loading wrapper around kokoro-onnx's Kokoro class."""

    def __init__(self, model_dir: str | Path | None = None, progress_cb=None):
        self.model_dir = Path(model_dir) if model_dir else default_model_dir()
        self.progress_cb = progress_cb
        self._kokoro = None

    # -- model management -------------------------------------------------
    @property
    def model_path(self) -> Path:
        return self.model_dir / MODEL_FILE

    @property
    def voices_path(self) -> Path:
        return self.model_dir / VOICES_FILE

    def model_ready(self) -> bool:
        return self.model_path.exists() and self.voices_path.exists()

    def ensure_model(self, progress_cb=None) -> None:
        """Download the model + voices if they are not cached yet."""
        cb = progress_cb or self.progress_cb
        if not self.voices_path.exists():
            if cb:
                cb(f"Downloading voices ({VOICES_FILE}) …")
            _download(VOICES_URL, self.voices_path)
        if not self.model_path.exists():
            if cb:
                cb(f"Downloading model ({MODEL_FILE}, ~311 MB) …")
            _download(MODEL_URL, self.model_path)

    # -- kokoro -----------------------------------------------------------
    def _load(self):
        if self._kokoro is None:
            self.ensure_model()
            from kokoro_onnx import Kokoro

            self._kokoro = Kokoro(str(self.model_path), str(self.voices_path))
        return self._kokoro

    def voices(self) -> list[str]:
        """All 54 voices shipped in the Kokoro voices file."""
        return sorted(self._load().get_voices())

    def synthesize(
        self,
        text: str,
        voice: str = "af_heart",
        speed: float = 1.0,
        pitch_semitones: float = 0.0,
        volume: float = 0.8,
        lang: str | None = None,
        progress_cb=None,
    ) -> tuple[np.ndarray, int]:
        """Synthesize text to audio.

        Returns ``(samples, sample_rate)`` — float32 mono samples at
        24 kHz. Long text is chunked automatically; ``progress_cb``
        is called as ``(done_chunks, total_chunks)``.
        """
        text = (text or "").strip()
        if not text:
            raise ValueError("No text to synthesize.")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("speed must be between 0.5 and 2.0")
        kokoro = self._load()
        lang = lang or voice_lang(voice)
        kokoro_lang = KOKORO_LANG_MAP.get(lang, lang)
        chunks = split_text(text)
        parts: list[np.ndarray] = []
        gap = np.zeros(int(SAMPLE_RATE * 0.15), dtype=np.float32)  # 150 ms
        for i, chunk in enumerate(chunks):
            samples, _sr = kokoro.create(
                chunk, voice=voice, speed=float(speed), lang=kokoro_lang
            )
            parts.append(np.asarray(samples, dtype=np.float32))
            if i < len(chunks) - 1:
                parts.append(gap)
            if progress_cb:
                progress_cb(i + 1, len(chunks))
        audio = np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)
        if pitch_semitones:
            audio = pitch_shift(audio, pitch_semitones)
        return apply_volume(audio, volume), SAMPLE_RATE
