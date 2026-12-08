"""Mesures qui justifient des choix techniques de Jarvis (refaites en direct) :
1. joindre Ollama par « localhost » ou par « 127.0.0.1 » ;
2. le mot d'activation « Ok Jarvis » : Whisper avec ou sans la phrase d'exemple, et les faux réveils ;
3. la transcription des commandes (large-v3-turbo sur GPU) : texte obtenu et temps de calcul.
"""

import statistics
import sys
import time
import urllib.request
import wave

import numpy as np
import sounddevice as sd

import lib

sys.path.insert(0, str(lib.ROOT))
from jarvis.config import Config  # noqa: E402
from jarvis.voice.stt import SpeechToText  # noqa: E402
from jarvis.voice.wakeword import after_phrase  # noqa: E402


def head(text: str) -> None:
    print("\n▶ " + text, flush=True)


def get(url: str) -> float:
    start = time.perf_counter()
    urllib.request.urlopen(url, timeout=10).read()
    return (time.perf_counter() - start) * 1000


def load(text: str) -> np.ndarray:
    with wave.open(lib.user_wav(text)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768


head("1. Ollama : « localhost » contre « 127.0.0.1 » (10 requêtes chacun, GET /api/version)")
for host in ("localhost", "127.0.0.1"):
    times = [get("http://{}:11434/api/version".format(host)) for _ in range(10)]
    print("   {:<10} moyenne {:7.1f} ms   min {:7.1f} ms   max {:7.1f} ms".format(
        host, statistics.mean(times), min(times), max(times)), flush=True)
print("   → Jarvis utilise 127.0.0.1 (config.yaml) : sous Windows, « localhost » essaie d'abord l'IPv6,", flush=True)
print("     où Ollama n'écoute pas.", flush=True)

head("Chargement de Whisper large-v3-turbo sur la carte graphique...")
cfg = Config()
stt = SpeechToText(cfg.get("stt.model"), "cuda", "fr", cfg.get("stt.prompt"))
t = time.perf_counter()
stt.load()
print("   chargé en {:.1f} s".format(time.perf_counter() - t), flush=True)

head("2. Mot d'activation : premier jet de Whisper (faisceau 1) AVEC et SANS la phrase d'exemple « Ok Jarvis. »")
phrases = [("Ok Jarvis.", True), ("Ok Jarvis, lance Spotify.", True), ("Okay Jarvis, quelle heure est-il ?", True),
           ("Ok, j'ai vu.", False), ("Ok, d'accord.", False), ("Oh, c'est joli !", False),
           ("Tu as vu le film avec Jarvis ?", False)]
score = {"avec": 0, "sans": 0}
for text, expected in phrases:
    audio = load(text)
    sd.play(audio, 16000)
    sd.wait()
    line = "   {:<36} attendu {:<9}".format("« " + text + " »", "RÉVEIL" if expected else "rien")
    for label, hint in (("avec", "Ok Jarvis."), ("sans", "")):
        start = time.perf_counter()
        segments, _ = stt._model.transcribe(audio, language="fr", beam_size=1, initial_prompt=hint or None,
                                            vad_filter=False)
        heard = " ".join(s.text.strip() for s in segments).strip()
        ms = (time.perf_counter() - start) * 1000
        woke = after_phrase(heard, "ok jarvis") is not None
        good = woke == expected
        score[label] += good
        line += "\n      {} exemple : {:<40} {} {} ({:.0f} ms)".format(
            label, "« " + heard + " »", "✓" if good else "✗", "réveil" if woke else "rien", ms)
    print(line, flush=True)
    time.sleep(0.3)
print("\n   Bonnes décisions : AVEC l'exemple {}/{}   SANS l'exemple {}/{}".format(
    score["avec"], len(phrases), score["sans"], len(phrases)), flush=True)

head("3. Commandes complètes (faisceau 5, vocabulaire de config.yaml)")
for text in ["Mets pause, attends 5 secondes et passe à la suivante.", "Mon code wifi est 4821.",
             "Ajoute une séance de sport vendredi à 18 heures.", "Lance Counter Strike 2."]:
    audio = load(text)
    sd.play(audio, 16000)
    sd.wait()
    start = time.perf_counter()
    heard = stt.transcribe(audio)
    print("   dit : {:<55} entendu : {:<55} {:.0f} ms".format(
        "« " + text + " »", "« " + heard + " »", (time.perf_counter() - start) * 1000), flush=True)
print("\n✓ Mesures terminées", flush=True)
