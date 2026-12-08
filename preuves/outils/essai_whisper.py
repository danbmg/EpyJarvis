"""Essai : comment Whisper transcrit des phrases de la voix de synthèse (avec la config de Jarvis)."""
import sys
import wave

import numpy as np

import lib

sys.path.insert(0, str(lib.ROOT))
from jarvis.config import Config  # noqa: E402
from jarvis.voice.stt import SpeechToText  # noqa: E402

cfg = Config()
stt = SpeechToText(cfg.get("stt.model"), "cuda", "fr", cfg.get("stt.prompt"))
stt.load()
for text in sys.argv[1:]:
    with wave.open(lib.user_wav(text)) as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    print(repr(text), "->", repr(stt.transcribe(audio)), "| premier jet :", repr(stt.transcribe(audio, "Ok Jarvis.")))
