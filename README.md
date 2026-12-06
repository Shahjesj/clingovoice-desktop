# ClingoVoice — Free Desktop AI Text-to-Speech

> **Public portfolio project** — built by [Shakhar Deb](https://github.com/Shahjesj), Python developer (MCA, IGNOU).
> A free, open-source desktop app that turns text into natural-sounding speech
> on your own computer. No account, no API key, no uploads, no queue.

This is a standalone spin-off inspired by the Kokoro neural text-to-speech
tool in [ClingoHub](https://clingohub.com) — rebuilt from scratch in Python
as a **desktop app**, so it runs faster than the browser version.

![ClingoVoice GUI](docs/screenshot.png)

## Why desktop is faster than the browser version

| | Browser TTS (ClingoHub) | ClingoVoice desktop |
|---|---|---|
| Where it runs | In the browser tab, competing with the page | Native ONNX Runtime, full CPU |
| Uploads | Audio/models stream through the browser | Nothing leaves your computer |
| Queue / limits | One clip at a time, tab must stay open | Batch mode: whole documents, unattended |
| Output | Download one file at a time | Auto-saved to a folder + history |
| Offline | Needs the page + models loaded | Works fully offline after first run |
| Install | — | A real app you install once |

## Features

- **15 curated voices** (54 in the model): American, British, Hindi, Japanese
  and Mandarin voices, male and female — e.g. Heart, Bella, Sarah, Adam,
  Michael, Emma, George, Alpha (Hindi), Omega (Hindi)
- **▶ Preview voice:** hear a short sample in any voice *before* selecting
  it — the button next to the voice dropdown plays a ~5–8 s preview
  **instantly**. All 15 previews are pre-installed and bundled with the
  app in `clingovoice/previews/<voice>.wav` (~5 MB total), so Preview
  never generates live and never needs the model. Only a voice with no
  bundled preview falls back to generating once and caching it in
  `~/.cache/clingovoice/previews/`.
  CLI: `python -m clingovoice --preview-voice af_bella`
- **Languages:** English (US/UK), Hindi, Japanese, Mandarin (+ Spanish,
  French, Italian, Portuguese available in the full voice list)
- **Speed 0.5×–2.0×, pitch −12…+12 semitones, volume** sliders
- **Paste text or open `.txt` / `.md` files**, live word/character count
- **Generate, Play, Save as WAV or MP3** (MP3 needs ffmpeg)
- **History** of every generation — double-click to replay it
- **Batch mode (CLI):** one audio file per paragraph
- **Settings file** remembers your voice, speed, pitch, volume, output folder
- **100% offline** after the one-time model download, **no API key**

## Engine

**Kokoro-82M via `kokoro-onnx`** — the same 82M-parameter neural TTS model
ClingoHub runs in the browser (ONNX Runtime Web). Here it runs natively
with `onnxruntime` on CPU: 24 kHz audio, ~real-time or faster on a modern
laptop. The `espeak-ng` phonemizer is bundled in the Python wheel, so
there is no system dependency to install on Linux.

Why Kokoro and not Piper? Piper is smaller, but Kokoro is the exact model
ClingoHub uses, it has 54 voices including Hindi, and its quality is
noticeably more natural. If you prefer Piper, the engine is isolated in
`clingovoice/engine.py` — swap the `synthesize()` implementation and keep
the GUI/CLI untouched.

Model files (downloaded once on first run, ~338 MB total, cached in
`~/.cache/clingovoice/models`):
- `kokoro-v1.0.onnx` (~311 MB) — the neural model
- `voices-v1.0.bin` (~27 MB) — all 54 voice embeddings

## Install

**Requirements:** Python 3.10+, ~400 MB disk for the model, ffmpeg only for MP3 export / in-app playback on Linux.

### Windows

```bat
run.bat
```

### macOS / Linux

```bash
./run.sh
# or manually:
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m clingovoice
```

First launch downloads the model once (~338 MB) and then opens the GUI.
After that, no internet is needed.

### Standalone executable (no Python needed)

```bash
./build_exe.sh        # produces dist/ClingoVoice
```

The model is *not* bundled into the executable (that would make it
~400 MB); it still downloads once on first run.

## Usage

### GUI

1. Pick a language, then a voice.
2. Click **▶ Preview voice** to hear a short sample in that voice first.
3. Type/paste text (or **Open .txt/.md…**).
3. Adjust speed / pitch / volume.
4. **▶ Generate** — audio plays from the history entry and is saved to
   `~/ClingoVoice/clingovoice-YYYYMMDD-HHMMSS.wav`.
5. **Save WAV / Save MP3** to export a copy anywhere.

### Command line

```bash
# One clip
python -m clingovoice --text "Hello world" --voice af_bella --output hello.wav

# From a file, faster voice, MP3 output
python -m clingovoice --file chapter.txt --speed 1.25 --format mp3 --output chapter.mp3

# Batch: one file per paragraph
python -m clingovoice --file story.txt --batch --output-dir out/

# Hindi
python -m clingovoice --text "नमस्ते, यह क्लिंगोवॉइस है।" --voice hf_alpha --output hindi.wav

# List the curated voices
python -m clingovoice --list-voices

# Hear a voice before selecting it (cached preview, ~5–8 s)
python -m clingovoice --preview-voice af_bella
python -m clingovoice --preview-voice hf_alpha --output hindi-preview.wav
```

## Sample audio

[`samples/sample.wav`](samples/sample.wav) — 10.7 s, 24 kHz, generated with
the app itself (voice `af_heart`):

> “Hello, this is ClingoVoice, a free desktop text to speech app. Type
> anything, pick a voice, and generate audio right on your computer — no
> internet needed after the first run.”

## Voices

| Voice | Gender | Accent | Language |
|---|---|---|---|
| Heart, Bella, Sarah, Sky | Female | American | en-us |
| Adam, Michael, Eric | Male | American | en-us |
| Emma, Alice | Female | British | en-gb |
| George, Lewis | Male | British | en-gb |
| Alpha | Female | Hindi | hi |
| Omega | Male | Hindi | hi |
| Alpha | Female | Japanese | ja |
| Xiaoxiao | Female | Mandarin | zh |

The full 54-voice Kokoro list is available via `TTSEngine.voices()` and
`--list-voices` in the CLI.

## Project structure

```
clingovoice-desktop/
├── clingovoice/
│   ├── __init__.py      # package info
│   ├── __main__.py      # python -m clingovoice
│   ├── gui.py           # CustomTkinter desktop GUI (dark theme, teal accent)
│   ├── cli.py           # command-line interface + batch mode
│   ├── engine.py        # Kokoro-ONNX wrapper, model download, pitch shift
│   ├── preview.py       # voice previews — cached short samples per voice
│   ├── voices.py        # curated voice catalogue
│   ├── chunking.py      # sentence-aware text splitting
│   ├── audio.py         # WAV/MP3 I/O, playback
│   └── settings.py      # JSON settings + history
├── tests/               # pytest — 44 tests, all passing (incl. preview tests)
├── samples/sample.wav   # real generated sample (10.7 s)
├── docs/screenshot.png  # real GUI screenshot
├── requirements.txt
├── run.sh / run.bat     # one-command launchers
├── build_exe.sh         # PyInstaller build
└── clingovoice.spec     # PyInstaller spec
```

## Tests

```bash
pip install -r requirements.txt
python -m pytest tests -v        # 44 passed (includes real Kokoro generation + previews)
xvfb-run -a python -m pytest tests/test_gui.py -v   # headless GUI smoke test
```

The engine tests generate **real audio** with the downloaded model and
check duration, sample rate and that the output is not silent.

## Limitations

- First run downloads ~338 MB (model + voices) — after that, fully offline.
- Pitch shift is a simple resampling effect; large shifts (±12 st) sound
  artificial. Speed is native to the model and sounds natural.
- MP3 export and in-app playback on Linux need `ffmpeg` installed;
  WAV always works without it.
- Generation speed is CPU-bound: roughly real-time on a modern laptop,
  slower on very old hardware. GPU is not used.
- Hindi/Japanese/Mandarin quality is good but English voices are the
  strongest — that is a property of the Kokoro-82M model, not this app.

## Security / privacy

No secrets, no API keys, no telemetry, no network calls except the
one-time model download from the official kokoro-onnx GitHub release.
Your text and audio never leave your computer.

## License

Apache-2.0 — free and open source. Kokoro-82M is Apache-2.0 by Hexgrad.
