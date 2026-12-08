"""Lance Jarvis SANS modifier son code, pour enregistrer les preuves :

- micro simulé : sounddevice.InputStream est remplacé par un micro virtuel. Une phrase « dite » est un fichier WAV
  (voix de synthèse Windows) : elle est jouée sur les haut-parleurs (on l'entend dans la vidéo) et envoyée dans le
  micro virtuel, que Jarvis écoute exactement comme le vrai (Silero, Whisper, « Ok Jarvis »...) ;
- commande à distance (127.0.0.1:8799, une ligne JSON par requête) : dire une phrase, taper une phrase dans le champ
  texte, lire l'état, placer la fenêtre ;
- journal horodaté de tous les événements du moteur (états, transcriptions, étapes de l'agent, réponses, voix).

Lancement : python preuves/outils/harness.py [journal.jsonl]
"""

from __future__ import annotations

import ctypes
import json
import os
import queue
import socketserver
import sys
import threading
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

RATE = 16000
EVENTS_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "preuves" / "logs" / "events.jsonl"
EVENTS_PATH.parent.mkdir(parents=True, exist_ok=True)

_events: list[dict] = []
_events_lock = threading.Lock()


def record(kind: str, data=None) -> None:
    event = {"t": time.time(), "kind": kind, "data": data}
    with _events_lock:
        _events.append(event)
        with EVENTS_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- micro virtuel

class VirtualMic:
    """Une ligne de temps à 16 kHz : du silence (léger bruit de fond) et les phrases injectées."""

    def __init__(self) -> None:
        self.t0 = time.monotonic()
        self.clips: list[tuple[int, np.ndarray]] = []
        self.lock = threading.Lock()
        self.rng = np.random.default_rng(0)

    def now(self) -> int:
        return int((time.monotonic() - self.t0) * RATE)

    def inject(self, samples: np.ndarray, delay: float = 0.05) -> int:
        start = self.now() + int(delay * RATE)
        with self.lock:
            self.clips = [(s, c) for s, c in self.clips if s + len(c) > self.now() - RATE * 30]
            self.clips.append((start, samples))
        return start

    def chunk(self, a: int, b: int) -> np.ndarray:
        out = self.rng.normal(0, 3e-4, b - a).astype(np.float32)  # bruit de fond d'un micro réel, sous le seuil
        with self.lock:
            clips = list(self.clips)
        for start, clip in clips:
            lo, hi = max(a, start), min(b, start + len(clip))
            if lo < hi:
                out[lo - a:hi - a] += clip[lo - start:hi - start]
        return out


MIC = VirtualMic()


class FakeInputStream:
    """Remplace sounddevice.InputStream (lecture bloquante ou rappel), en temps réel, depuis le micro virtuel."""

    def __init__(self, samplerate=RATE, channels=1, dtype="float32", blocksize=1600, callback=None, **_kw) -> None:
        assert int(samplerate) == RATE and channels == 1, (samplerate, channels)
        self.samplerate, self.channels, self.dtype = samplerate, channels, dtype
        self.blocksize = blocksize or 1600
        self.callback = callback
        self.active = False
        self._cursor = 0
        self._thread: threading.Thread | None = None

    def _convert(self, block: np.ndarray) -> np.ndarray:
        if self.dtype == "int16":
            return (np.clip(block, -1, 1) * 32767).astype(np.int16).reshape(-1, 1)
        return block.astype(np.float32).reshape(-1, 1)

    def _wait(self, frames: int) -> np.ndarray:
        end = self._cursor + frames
        while MIC.now() < end:
            time.sleep(max(0.002, (end - MIC.now()) / RATE))
        block = MIC.chunk(self._cursor, end)
        self._cursor = end
        return block

    def start(self) -> None:
        self._cursor = MIC.now()
        self.active = True
        if self.callback:
            self._thread = threading.Thread(target=self._loop, daemon=True, name="fake-mic")
            self._thread.start()

    def _loop(self) -> None:
        while self.active:
            block = self._convert(self._wait(self.blocksize))
            if self.active:
                self.callback(block, self.blocksize, None, sd.CallbackFlags())

    def read(self, frames: int):
        return self._convert(self._wait(frames)), False

    def stop(self) -> None:
        self.active = False
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(1)

    def close(self) -> None:
        self.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.close()


sd.InputStream = FakeInputStream  # Jarvis lit `sd.InputStream` à chaque ouverture du micro


def play_and_inject(path: str) -> dict:
    """Joue la phrase sur la sortie par défaut (audible dans l'enregistrement) et l'envoie au micro virtuel."""
    with wave.open(path, "rb") as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1 and w.getsampwidth() == 2, path
        audio = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    audio = audio / max(1e-3, float(np.abs(audio).max())) * 0.6
    tail = np.zeros(int(0.15 * RATE), np.float32)
    out = sd.OutputStream(samplerate=RATE, channels=1, dtype="float32")  # pas sd.play : Jarvis l'utilise pour parler
    out.start()
    start = time.time()
    MIC.inject(audio, delay=0.03)
    record("inject", {"wav": os.path.basename(path), "duration": round(len(audio) / RATE, 2)})
    out.write(np.concatenate([audio, tail]).reshape(-1, 1))
    out.stop()
    out.close()
    return {"start": start, "duration": len(audio) / RATE}


# ---------------------------------------------------------------- Jarvis instrumenté

from jarvis.engine import Engine  # noqa: E402  (après le remplacement du micro)
from jarvis.voice import tts as _tts  # noqa: E402

_STATE = {"value": "thinking", "since": time.time()}
_orig_emit = Engine._emit


def _emit(self, kind, data=None):
    value = data.value if hasattr(data, "value") else data
    if kind == "state":
        if value != _STATE["value"]:
            _STATE["value"], _STATE["since"] = value, time.time()
            record("state", value)
    else:
        record(kind, value)
    return _orig_emit(self, kind, data)


Engine._emit = _emit
_orig_speak = _tts.TextToSpeech.speak


def _speak(self, text):
    record("speak_start", text)
    try:
        return _orig_speak(self, text)
    finally:
        record("speak_end", None)


_tts.TextToSpeech.speak = _speak

from jarvis import agent as _agent  # noqa: E402

_orig_run_calls = _agent.Agent._run_calls


def _run_calls(self, calls):
    """Journalise les appels d'outils bruts du modèle (avant validation), arguments des outils privés masqués."""
    for call in calls:
        fn = call.get("function", {})
        tool = self.toolbox.get(fn.get("name"))
        record("call", {"name": fn.get("name"),
                        "arguments": "(privé)" if tool and tool.private else fn.get("arguments")})
    return _orig_run_calls(self, calls)


_agent.Agent._run_calls = _run_calls

from jarvis import APP_ID  # noqa: E402
from jarvis.ui import app as ui_app  # noqa: E402

APP: ui_app.JarvisApp | None = None
UI_CALLS: queue.Queue = queue.Queue()


def on_ui(fn) -> object:
    """Exécute fn dans le thread de l'interface et attend son résultat."""
    done = threading.Event()
    box = {}

    def run():
        try:
            box["value"] = fn()
        except Exception as exc:  # noqa: BLE001
            box["error"] = repr(exc)
        done.set()

    UI_CALLS.put(run)
    done.wait(30)
    if "error" in box:
        raise RuntimeError(box["error"])
    return box.get("value")


def _pump() -> None:
    try:
        while True:
            UI_CALLS.get_nowait()()
    except queue.Empty:
        pass
    APP.after(30, _pump)


def type_text(text: str, cps: float = 22.0) -> None:
    """Tape la phrase dans le champ texte, caractère par caractère (visible à l'écran), puis l'envoie."""
    on_ui(lambda: (APP._entry.delete(0, "end"), APP._entry.focus_set()))
    for ch in text:
        on_ui(lambda ch=ch: APP._entry.insert("end", ch))
        time.sleep(1 / cps)
    time.sleep(0.25)
    record("typed", text)
    on_ui(APP._send)


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        req = json.loads(self.rfile.readline().decode("utf-8"))
        cmd = req.get("cmd")
        try:
            if cmd == "ping":
                res = {"ok": True}
            elif cmd == "say":
                res = play_and_inject(req["wav"])
            elif cmd == "type":
                type_text(req["text"], req.get("cps", 22.0))
                res = {"ok": True}
            elif cmd == "state":
                res = {"state": _STATE["value"], "since": _STATE["since"], "now": time.time()}
            elif cmd == "events":
                since = req.get("since", 0)
                with _events_lock:
                    res = {"events": [e for e in _events if e["t"] >= since]}
            elif cmd == "mark":
                record("mark", req.get("label"))
                res = {"ok": True}
            elif cmd == "geometry":
                def place():
                    APP.state("normal")
                    APP.geometry(req["geom"])
                    APP.attributes("-topmost", bool(req.get("topmost", True)))
                    APP.lift()
                on_ui(place)
                res = {"ok": True}
            elif cmd == "clear":
                def clear():
                    APP._chat.configure(state="normal")
                    APP._chat._textbox.delete("1.0", "end")
                    APP._chat.configure(state="disabled")
                on_ui(clear)
                res = {"ok": True}
            elif cmd == "quit":
                on_ui(APP._close)
                res = {"ok": True}
            else:
                res = {"error": "commande inconnue : {}".format(cmd)}
        except Exception as exc:  # noqa: BLE001
            res = {"error": repr(exc)}
        self.wfile.write((json.dumps(res, ensure_ascii=False) + "\n").encode("utf-8"))


def main() -> None:
    global APP
    if ui_app._already_running():
        print("Jarvis tourne déjà : ferme-le d'abord.")
        return
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    record("harness_start", {"events": str(EVENTS_PATH)})
    APP = ui_app.JarvisApp()
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 8799), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True, name="control").start()
    APP.after(30, _pump)
    APP.mainloop()
    record("harness_stop", None)
    server.shutdown()


if __name__ == "__main__":
    main()
