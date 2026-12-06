"""ClingoVoice — free, open-source, offline desktop text-to-speech.

Powered by Kokoro-82M (ONNX) running locally on CPU. No API key,
no account, no uploads — your text never leaves your computer.
"""

__version__ = "1.0.0"
__author__ = "Shakhar Deb"
__license__ = "Apache-2.0"

from .voices import VOICES, LANGUAGES, voice_lang, get_voice

__all__ = ["__version__", "VOICES", "LANGUAGES", "voice_lang", "get_voice"]
