# ClingoVoice sample audio

`samples/sample.wav` — 10.7 seconds, 24 kHz mono WAV (503 KB), generated
by ClingoVoice itself with voice `af_heart`, speed 1.0:

> "Hello, this is ClingoVoice, a free desktop text to speech app. Type
> anything, pick a voice, and generate audio right on your computer — no
> internet needed after the first run."

Verified with ffprobe: 00:00:10.71, pcm_s16le, 24000 Hz, RMS 0.0625
(non-silent). Regenerate it with:

```bash
python -m clingovoice --text "Hello, this is ClingoVoice, a free desktop text to speech app." --voice af_heart --output samples/sample.wav
```
