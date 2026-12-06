"""Audio file helpers: WAV writing/reading, MP3 export, playback."""

import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import soundfile as sf


def write_wav(path: str | Path, samples: np.ndarray, sample_rate: int) -> Path:
    """Write float32 mono samples as 16-bit PCM WAV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(samples, dtype=np.float32), sample_rate,
             subtype="PCM_16")
    return path


def wav_info(path: str | Path) -> dict:
    """Duration / sample-rate / channels for a WAV file (stdlib only)."""
    with wave.open(str(path), "rb") as w:
        frames = w.getnframes()
        sr = w.getframerate()
        return {
            "duration": frames / sr if sr else 0.0,
            "sample_rate": sr,
            "channels": w.getnchannels(),
            "frames": frames,
            "sample_width": w.getsampwidth(),
        }


def rms(samples: np.ndarray) -> float:
    """Root-mean-square level; ~0 means silence."""
    arr = np.asarray(samples, dtype=np.float64)
    if arr.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(arr ** 2)))


def is_silent(samples: np.ndarray, threshold: float = 1e-4) -> bool:
    return rms(samples) < threshold


def wav_to_mp3(wav_path: str | Path, mp3_path: str | Path | None = None) -> Path:
    """Convert WAV to MP3 with ffmpeg (must be installed).

    Raises RuntimeError with a clear message when ffmpeg is missing.
    """
    wav_path = Path(wav_path)
    mp3_path = Path(mp3_path) if mp3_path else wav_path.with_suffix(".mp3")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "ffmpeg is required for MP3 export. Install it "
            "(https://ffmpeg.org/download.html) or save as WAV instead."
        )
    result = subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(wav_path),
         "-codec:a", "libmp3lame", "-q:a", "3", str(mp3_path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr.strip()}")
    return mp3_path


def play_wav(path: str | Path):
    """Play a WAV file with the best available player.

    Returns the subprocess Popen object (or None for winsound), so the
    caller can stop it. Raises RuntimeError if no player is found.
    """
    path = str(path)
    if sys.platform == "win32":
        import winsound

        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        return None
    if sys.platform == "darwin":
        return subprocess.Popen(["afplay", path])
    for player in ("ffplay", "aplay", "paplay"):
        exe = shutil.which(player)
        if exe:
            args = [exe, "-nodisp", "-autoexit", "-loglevel", "quiet", path] \
                if player == "ffplay" else [exe, path]
            return subprocess.Popen(args, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
    raise RuntimeError(
        "No audio player found (tried ffplay, aplay, paplay). "
        "Install ffmpeg to play audio in-app, or open the WAV file directly."
    )


def stop_playback(proc) -> None:
    """Stop a playback process returned by :func:`play_wav`."""
    if proc is None:
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(None, winsound.SND_PURGE)
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
