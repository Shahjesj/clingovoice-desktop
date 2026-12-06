"""Command-line interface for ClingoVoice.

Examples
--------
    python -m clingovoice --text "Hello world" --voice af_bella
    python -m clingovoice --file chapter.txt --output chapter.wav
    python -m clingovoice --file story.txt --batch --output-dir out/
    python -m clingovoice --list-voices
    python -m clingovoice --gui

With no arguments, the GUI is launched.
"""

import argparse
import sys
from pathlib import Path

from .audio import wav_to_mp3, write_wav
from .chunking import split_paragraphs
from .engine import TTSEngine
from .preview import get_preview, preview_duration
from .settings import add_history, load_settings
from .voices import VOICES, get_voice, voice_lang


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="clingovoice",
        description="Free offline desktop text-to-speech (Kokoro-82M, local).",
    )
    p.add_argument("--text", help="Text to speak.")
    p.add_argument("--file", help="Read text from a .txt/.md file.")
    p.add_argument("--voice", default=None,
                   help="Voice id (default: from settings).")
    p.add_argument("--lang", default=None,
                   help="Language code, e.g. en-us, en-gb, hi (default: from voice).")
    p.add_argument("--speed", type=float, default=None,
                   help="Speaking speed 0.5–2.0 (default 1.0).")
    p.add_argument("--pitch", type=float, default=0.0,
                   help="Pitch shift in semitones, -12 to +12 (default 0).")
    p.add_argument("--volume", type=float, default=None,
                   help="Volume 0.0–1.5 (default 0.8).")
    p.add_argument("--output", "-o", default=None,
                   help="Output WAV file (default: output.wav in the output dir).")
    p.add_argument("--output-dir", default=None,
                   help="Folder for outputs (default: from settings).")
    p.add_argument("--format", choices=["wav", "mp3"], default="wav",
                   help="Output format (default wav; mp3 needs ffmpeg).")
    p.add_argument("--batch", action="store_true",
                   help="Batch mode: one audio file per paragraph of --file/--text.")
    p.add_argument("--list-voices", action="store_true",
                   help="List the curated voices and exit.")
    p.add_argument("--preview-voice", default=None, metavar="VOICE_ID",
                   help="Generate (or reuse the cached) preview for a voice, "
                        "e.g. --preview-voice af_bella. Use --output to save "
                        "a copy elsewhere; otherwise the cached preview path "
                        "is printed.")
    p.add_argument("--gui", action="store_true", help="Launch the desktop GUI.")
    return p


def list_voices() -> int:
    print(f"{'Voice':<14}{'Gender':<8}{'Accent':<10}{'Lang':<6}Name")
    for v in VOICES:
        print(f"{v.id:<14}{v.gender:<8}{v.accent:<10}{v.lang:<6}{v.name}")
    print("\nUse --voice <id>. The full 54-voice Kokoro list is available "
          "in the GUI voice menu.")
    print("Hear a voice first: python -m clingovoice --preview-voice af_bella")
    return 0


def preview_voice_cli(voice_id: str, lang: str | None, output: str | None) -> int:
    """Generate/reuse a voice preview, print its path, try to play it."""
    try:
        voice = get_voice(voice_id)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    lang = lang or voice.lang
    engine = TTSEngine()
    if not engine.model_ready():
        print("First run: downloading the Kokoro model (~338 MB)…")
    engine.ensure_model()
    path = get_preview(engine, voice=voice.id, lang=lang)
    if output:
        import shutil

        dest = Path(output)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
        path = dest
    print(f"Preview: {path} ({preview_duration(path):.1f}s, "
          f"voice={voice.id}, lang={lang})")
    try:
        from .audio import play_wav

        play_wav(path)
        print("Playing preview…")
    except RuntimeError:
        print("Could not play audio here — open the file to listen.")
    return 0


def _resolve_output(settings, args, name: str) -> Path:
    out_dir = Path(args.output_dir or settings["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / name


def _save(samples, sr, out_path: Path, fmt: str) -> Path:
    wav_path = out_path.with_suffix(".wav")
    write_wav(wav_path, samples, sr)
    if fmt == "mp3":
        mp3 = wav_to_mp3(wav_path)
        wav_path.unlink(missing_ok=True)
        return mp3
    return wav_path


def run_cli(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.list_voices:
        return list_voices()
    if args.preview_voice:
        return preview_voice_cli(args.preview_voice, args.lang, args.output)
    if args.gui or (not args.text and not args.file):
        from .gui import main as gui_main

        gui_main()
        return 0

    settings = load_settings()
    voice = args.voice or settings["voice"]
    speed = args.speed if args.speed is not None else settings["speed"]
    volume = args.volume if args.volume is not None else settings["volume"]
    lang = args.lang or voice_lang(voice)
    if not 0.5 <= speed <= 2.0:
        print("error: --speed must be between 0.5 and 2.0", file=sys.stderr)
        return 2

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        text = args.text or ""
    if not text.strip():
        print("error: no text given (use --text or --file)", file=sys.stderr)
        return 2

    engine = TTSEngine()
    if not engine.model_ready():
        print("First run: downloading the Kokoro model (~338 MB)…")
    engine.ensure_model()

    if args.batch:
        paragraphs = split_paragraphs(text)
        if not paragraphs:
            print("error: no paragraphs found for batch mode", file=sys.stderr)
            return 2
        base = Path(args.output or "output").stem
        for i, para in enumerate(paragraphs, 1):
            samples, sr = engine.synthesize(
                para, voice=voice, speed=speed,
                pitch_semitones=args.pitch, volume=volume, lang=lang,
            )
            out = _resolve_output(settings, args, f"{base}_{i:03d}.wav")
            final = _save(samples, sr, out, args.format)
            add_history(final, para, voice, speed)
            print(f"[{i}/{len(paragraphs)}] {final}")
        print(f"Done: {len(paragraphs)} files.")
        return 0

    samples, sr = engine.synthesize(
        text, voice=voice, speed=speed,
        pitch_semitones=args.pitch, volume=volume, lang=lang,
    )
    if args.output:
        out = Path(args.output)
    else:
        out = _resolve_output(settings, args, "output.wav")
    final = _save(samples, sr, out, args.format)
    add_history(final, text, voice, speed)
    from .audio import wav_info, rms

    info = wav_info(final) if final.suffix == ".wav" else {"duration": len(samples) / sr}
    print(f"Saved: {final} ({info['duration']:.1f}s, voice={voice}, "
          f"speed={speed}, rms={rms(samples):.4f})")
    return 0


def main(argv=None) -> int:
    return run_cli(argv)


if __name__ == "__main__":
    raise SystemExit(main())
