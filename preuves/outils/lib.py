"""Outils communs aux scénarios de preuve : voix de l'utilisateur, pilotage de Jarvis, enregistrement de l'écran
et du son, sous-titres, fenêtres."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

ctypes.windll.shcore.SetProcessDpiAwareness(2)  # coordonnées en vrais pixels (écran à 125 %)

HERE = Path(__file__).resolve().parent
PREUVES = HERE.parent
ROOT = PREUVES.parent
VOICES = HERE / "voix"
WORK = HERE / "_travail"
VIDEOS = PREUVES / "videos"
CAPTURES = PREUVES / "captures"
LOGS = PREUVES / "logs"
for d in (VOICES, WORK, VIDEOS, CAPTURES, LOGS):
    d.mkdir(parents=True, exist_ok=True)

FFMPEG = r"C:\Program Files\ShareX\ffmpeg.exe"
PYTHON = r"C:\delivery\2\Jarvis\.venv\Scripts\python.exe"
SCREEN = (0, 0, 3440, 1440)          # écran principal, en pixels réels
OUT_W, OUT_H = 2580, 1080            # vidéo finale (x 0,75)
SCALE = OUT_W / SCREEN[2]
JARVIS_RECT = (2430, 30, 990, 1340)  # fenêtre Jarvis à droite : x, y, largeur, hauteur (pixels réels)
APP_ZONE = (30, 150, 2380, 1230)    # où placer l'application testée (pixels réels)

sys.path.insert(0, str(HERE))


def log(*args) -> None:
    print(time.strftime("%H:%M:%S"), *args, flush=True)


# ---------------------------------------------------------------- voix de l'utilisateur

def user_wav(text: str, rate: int = 0) -> str:
    """Phrase de l'utilisateur en WAV 16 kHz mono, voix Windows « Hortense » (fr-FR), mise en cache."""
    key = hashlib.sha1("{}|{}".format(text, rate).encode()).hexdigest()[:10]
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower())[:40].strip("_")
    path = VOICES / "{}_{}.wav".format(slug, key)
    if not path.exists():
        script = (
            "Add-Type -AssemblyName System.Speech;"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$s.SelectVoice('Microsoft Hortense Desktop'); $s.Rate = {rate};"
            "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,"
            " [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono);"
            "$s.SetOutputToWaveFile('{path}', $f); $s.Speak([Console]::In.ReadToEnd()); $s.Dispose()"
        ).format(rate=rate, path=str(path))
        subprocess.run(["powershell", "-NoProfile", "-Command", script], input=text.encode("utf-8"),
                       check=True, capture_output=True)
    return str(path)


# ---------------------------------------------------------------- Jarvis (harnais)

class Jarvis:
    def __init__(self, port: int = 8799) -> None:
        self.port = port
        self.proc: subprocess.Popen | None = None

    def call(self, cmd: str, timeout: float = 120, **kw) -> dict:
        with socket.create_connection(("127.0.0.1", self.port), timeout=timeout) as s:
            s.sendall((json.dumps({"cmd": cmd, **kw}, ensure_ascii=False) + "\n").encode("utf-8"))
            data = b""
            while not data.endswith(b"\n"):
                part = s.recv(65536)
                if not part:
                    break
                data += part
        res = json.loads(data.decode("utf-8"))
        if "error" in res:
            raise RuntimeError(res["error"])
        return res

    def alive(self) -> bool:
        try:
            self.call("ping", timeout=2)
            return True
        except OSError:
            return False

    def launch(self, events_path: Path) -> None:
        if self.alive():
            return
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        pythonw = PYTHON.replace("python.exe", "pythonw.exe")
        self.proc = subprocess.Popen([pythonw, str(HERE / "harness.py"), str(events_path)], cwd=str(ROOT), env=env)
        for _ in range(100):
            if self.alive():
                return
            time.sleep(0.2)
        raise RuntimeError("le harnais ne répond pas")

    def state(self) -> str:
        return self.call("state")["state"]

    def say(self, text: str, rate: int = 0) -> dict:
        log("  VOUS (voix) :", text)
        return self.call("say", wav=user_wav(text, rate))

    def type(self, text: str, cps: float = 22.0) -> None:
        log("  VOUS (clavier) :", text)
        self.call("type", text=text, cps=cps)

    def events(self, since: float = 0) -> list[dict]:
        return self.call("events", since=since)["events"]

    def wait_state(self, states, timeout: float = 30) -> bool:
        states = {states} if isinstance(states, str) else set(states)
        end = time.time() + timeout
        while time.time() < end:
            if self.state() in states:
                return True
            time.sleep(0.1)
        return False

    def wait_done(self, since: float, quiet: float = 1.5, timeout: float = 90, activity_timeout: float = 15) -> list[dict]:
        """Attend que Jarvis ait réagi (après `since`) puis soit revenu au repos depuis `quiet` secondes."""
        end = time.time() + timeout
        active = False
        while time.time() < end:
            st = self.call("state")
            if not active:
                active = st["since"] >= since and st["state"] not in ("idle", "sleeping") or \
                    any(e["kind"] in ("user", "jarvis", "step") for e in self.events(since))
                if not active and time.time() - since > activity_timeout:
                    log("  ! aucune réaction de Jarvis")
                    break
            elif st["state"] in ("idle", "sleeping") and st["now"] - st["since"] >= quiet:
                break
            time.sleep(0.15)
        evs = self.events(since)
        for e in evs:
            if e["kind"] in ("user", "jarvis", "error", "step", "info", "call"):
                log("   [{}] {}".format(e["kind"], str(e["data"])[:160].replace("\n", " | ")))
        return evs

    def ask(self, text: str, voice: bool = True, quiet: float = 1.5, timeout: float = 90) -> list[dict]:
        since = time.time()
        if voice:
            self.say(text)
        else:
            self.type(text)
        return self.wait_done(since, quiet=quiet, timeout=timeout)

    def answer(self, text: str, voice: bool = True, quiet: float = 1.5, timeout: float = 90) -> list[dict]:
        """Répond à une question de confirmation : attend que Jarvis écoute, puis parle."""
        if voice:
            self.wait_state("listening", 20)
            time.sleep(0.3)
        return self.ask(text, voice, quiet, timeout)

    def ready(self, timeout: float = 120) -> None:
        """Attend la fin du chargement (annonce et écoute de bienvenue comprises)."""
        end = time.time() + timeout
        while time.time() < end:
            evs = self.events(0)
            if any(e["kind"] == "info" and "quand tu veux" in str(e["data"]) for e in evs) or \
                    any(e["kind"] == "user" for e in evs):
                if self.state() in ("idle", "sleeping"):
                    return
            time.sleep(0.3)
        raise RuntimeError("Jarvis n'est pas prêt")

    def place(self, rect=None) -> None:
        """Fenêtre Jarvis (par défaut à droite de l'écran principal), toujours visible au-dessus des applis testées."""
        found = windows(title="J.A.R.V.I.S")
        if found:
            hwnd = found[0][0]
            user32.ShowWindow(hwnd, 9)
            user32.SetWindowPos(hwnd, -1, *(rect or JARVIS_RECT), 0x0040)  # HWND_TOPMOST, SWP_SHOWWINDOW

    def quit(self) -> None:
        try:
            self.call("quit", timeout=5)
        except OSError:
            pass
        if self.proc:
            try:
                self.proc.wait(15)
            except subprocess.TimeoutExpired:
                self.proc.kill()


# ---------------------------------------------------------------- fenêtres

user32 = ctypes.WinDLL("user32", use_last_error=True)
_ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_uint]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]


def windows(process: str | None = None, title: str | None = None) -> list[tuple[int, str, str]]:
    """Fenêtres visibles : (hwnd, titre, processus)."""
    import psutil
    found = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if not buf.value:
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            name = psutil.Process(pid.value).name()
        except Exception:  # noqa: BLE001
            name = "?"
        if (process is None or name.lower() == process.lower()) and (title is None or title.lower() in buf.value.lower()):
            found.append((hwnd, buf.value, name))
        return True

    user32.EnumWindows(_ENUM(cb), 0)
    return found


def rect(hwnd: int) -> tuple[int, int, int, int]:
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def move(hwnd: int, x: int, y: int, w: int, h: int) -> None:
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE (sort de l'état agrandi)
    user32.SetWindowPos(hwnd, 0, x, y, w, h, 0x0040)  # SWP_SHOWWINDOW


def place_app(process: str | None = None, title: str | None = None, zone=APP_ZONE) -> int | None:
    found = windows(process, title)
    if not found:
        return None
    hwnd = found[0][0]
    move(hwnd, zone[0], zone[1], zone[2] - zone[0], zone[3] - zone[1])
    return hwnd


def foreground(hwnd: int) -> None:
    user32.keybd_event(0x12, 0, 0, 0)  # Alt : Windows autorise alors SetForegroundWindow
    user32.SetForegroundWindow(hwnd)
    user32.keybd_event(0x12, 0, 2, 0)


def kill(*names: str) -> None:
    for n in names:
        subprocess.run(["taskkill", "/IM", n, "/F"], capture_output=True)


# ---------------------------------------------------------------- fond de scène

class Backdrop:
    """Fond sombre plein écran (écran principal) avec le titre du test ; cache le bureau et VS Code."""

    def __init__(self) -> None:
        self.state = WORK / "backdrop.json"
        self.proc: subprocess.Popen | None = None
        self.n = 0

    def show(self, title: str, lines: list[str]) -> None:
        self.n += 1
        self.state.write_text(json.dumps({"title": title, "lines": lines, "raise": self.n}, ensure_ascii=False),
                              encoding="utf-8")
        if not self.proc or self.proc.poll() is not None:
            self.proc = subprocess.Popen([PYTHON.replace("python.exe", "pythonw.exe"), str(HERE / "backdrop.py"),
                                          str(self.state)])
        time.sleep(1.0)

    def lift(self) -> None:
        """Repasse le fond devant : une fenêtre réactivée par Windows (VS Code) peut l'avoir recouvert."""
        if self.state.exists():
            data = json.loads(self.state.read_text("utf-8"))
            self.n += 1
            data["raise"] = self.n
            self.state.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.8)

    def close(self) -> None:
        if self.proc:
            self.proc.kill()


# ---------------------------------------------------------------- enregistrement

def _ass_time(t: float) -> str:
    t = max(0.0, t)
    return "{}:{:02d}:{:05.2f}".format(int(t // 3600), int(t % 3600 // 60), t % 60)


def _ass_text(s: str) -> str:
    s = s.replace("\\", "/").replace("{", "(").replace("}", ")")
    return s.replace("\n", "\\N")


def _wrap(s: str, width: int) -> str:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:4]) + ("…" if len(lines) > 4 else "")


class Recorder:
    """Enregistre l'écran principal (ffmpeg gdigrab) et le son du PC (WASAPI loopback), puis assemble une vidéo
    sous-titrée : titre du test, phrases de l'utilisateur, réponses de Jarvis, vérifications automatiques."""

    def __init__(self, name: str, title: str, jarvis: Jarvis | None = None, region=SCREEN, out=(OUT_W, OUT_H),
                 captions: bool = True, check_align: int = 7, check_margins=(28, 900), blur=(),
                 normalize: bool = False) -> None:
        """region : zone filmée (pixels réels) ; out : taille de la vidéo ; blur : rectangles (x, y, w, h) de la vidéo
        à flouter ; captions : phrases et réponses sous-titrées ; check_align : position des vérifications (ASS) ;
        normalize : niveau sonore égalisé au montage (musique jouée bas par rapport aux voix)."""
        self.name, self.title, self.jarvis = name, title, jarvis
        self.region, self.out_size, self.captions = region, out, captions
        self.check_align, self.check_margins, self.blur = check_align, check_margins, list(blur)
        self.normalize = normalize
        self.raw_video = WORK / (name + "_video.mkv")
        self.raw_audio = WORK / (name + "_audio.wav")
        self.out = VIDEOS / (name + ".mp4")
        self.checks: list[tuple[float, str]] = []
        self.notes: list[tuple[float, float, str]] = []
        self.video_start: float | None = None
        self.started_at = 0.0

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    def start(self) -> None:
        from loopback import LoopbackRecorder
        self.audio = LoopbackRecorder(str(self.raw_audio))
        self.audio.start()
        x, y, w, h = self.region
        cmd = [FFMPEG, "-hide_banner", "-y", "-f", "gdigrab", "-framerate", "30", "-offset_x", str(x),
               "-offset_y", str(y), "-video_size", "{}x{}".format(w, h), "-i", "desktop",
               "-vf", "scale={}:{}:flags=lanczos".format(*self.out_size), "-c:v", "h264_nvenc", "-preset", "p5",
               "-cq", "19", "-pix_fmt", "yuv420p", str(self.raw_video)]
        self.ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
        self._stderr: list[str] = []
        threading.Thread(target=self._read_stderr, daemon=True).start()
        end = time.time() + 10
        while self.video_start is None and time.time() < end:
            time.sleep(0.05)
        self.started_at = time.time()
        log("● REC", self.name)
        time.sleep(0.8)

    def _read_stderr(self) -> None:
        buf = b""
        while True:
            c = self.ff.stderr.read(1)
            if not c:
                break
            if c in b"\r\n":
                line = buf.decode("utf-8", "replace")
                buf = b""
                self._stderr.append(line)
                m = re.search(r"start (\d{9,}\.\d+)", line)
                if m and self.video_start is None:
                    self.video_start = float(m.group(1))
            else:
                buf += c

    def check(self, text: str) -> None:
        """Vérification automatique faite par le script : affichée en vert dans la vidéo."""
        log("  ✔", text)
        self.checks.append((time.time(), text))

    def note(self, text: str, seconds: float = 5.0) -> None:
        """Encart explicatif temporaire."""
        self.notes.append((time.time(), time.time() + seconds, text))

    def stop(self) -> Path:
        time.sleep(1.2)
        self.stopped_at = time.time()
        try:
            self.ff.stdin.write(b"q")
            self.ff.stdin.flush()
        except OSError:
            pass
        self.ff.wait(30)
        self.audio.stop()
        log("■ STOP", self.name, "({:.0f} s)".format(self.stopped_at - self.started_at))
        return self._assemble()

    def _subtitles(self, path: Path, events: list[dict]) -> None:
        v0 = self.video_start
        end = self.stopped_at - v0 + 2
        head = """[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Segoe UI,40,&H00FFFFFF,&H00FFFFFF,&HB0170E0A,&HB0170E0A,1,0,0,0,100,100,0,0,3,14,0,7,24,24,22,1
Style: User,Segoe UI,36,&H00FFD400,&H00FFFFFF,&H50000000,&H50000000,1,0,0,0,100,100,0,0,3,12,0,1,28,900,150,1
Style: Jarvis,Segoe UI,34,&H00F0E6E0,&H00FFFFFF,&H50000000,&H50000000,0,0,0,0,100,100,0,0,3,12,0,1,28,900,40,1
Style: Check,Segoe UI,30,&H0088FF00,&H00FFFFFF,&H50000000,&H50000000,1,0,0,0,100,100,0,0,3,10,0,{ca},{cl},{cr},120,1
Style: Note,Segoe UI,30,&H0000AAFF,&H00FFFFFF,&H50000000,&H50000000,1,0,0,0,100,100,0,0,3,12,0,4,28,900,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""".format(w=self.out_size[0], h=self.out_size[1], ca=self.check_align, cl=self.check_margins[0],
           cr=self.check_margins[1])
        lines = ["Dialogue: 0,{},{},Title,,0,0,0,,{}".format(_ass_time(0), _ass_time(end), _ass_text(self.title))]
        # phrases de l'utilisateur (voix injectée ou clavier), réponses dites par Jarvis
        injects = [e for e in events if e["kind"] in ("inject", "typed")] if self.captions else []
        users = [e for e in events if e["kind"] == "user"]
        for e in injects:
            t = e["t"] - v0
            if e["kind"] == "inject":
                dur = e["data"]["duration"]
                heard = next((u for u in users if u["t"] > e["t"]), None)
                stop = (heard["t"] - v0 + 1.5) if heard else t + dur + 2
                text = _ass_text("VOUS (voix) : " + self._said.get(e["data"]["wav"], "…"))
                if heard and heard["t"] - e["t"] < 25:
                    text += "\\N{\\fs28\\c&HC8C8C8&}" + _ass_text("Whisper a entendu : « {} »".format(heard["data"]))
                lines.append("Dialogue: 1,{},{},User,,0,0,0,,{}".format(
                    _ass_time(t), _ass_time(max(stop, t + dur + 0.5)), text))
            else:
                lines.append("Dialogue: 1,{},{},User,,0,0,0,,{}".format(
                    _ass_time(t - 1.0), _ass_time(t + 3.5), _ass_text("VOUS (clavier) : " + e["data"])))
        starts = [e for e in events if e["kind"] == "speak_start"] if self.captions else []
        ends = [e for e in events if e["kind"] == "speak_end"]
        for s in starts:
            e = next((x for x in ends if x["t"] >= s["t"]), None)
            t1 = (e["t"] if e else s["t"] + 4) - v0 + 0.6
            said = s["data"] if "[[" not in s["data"] else "Jarvis Activated."  # phonèmes Piper de l'annonce
            lines.append("Dialogue: 1,{},{},Jarvis,,0,0,0,,{}".format(
                _ass_time(s["t"] - v0), _ass_time(t1), _ass_text("JARVIS : " + _wrap(said, 95))))
        for i, (t, text) in enumerate(self.checks):
            lines.append("Dialogue: 2,{},{},Check,,0,0,{},,{}".format(
                _ass_time(t - v0), _ass_time(end), 120 + 44 * i, _ass_text("✔ " + text)))
        for t0, t1, text in self.notes:
            lines.append("Dialogue: 2,{},{},Note,,0,0,0,,{}".format(_ass_time(t0 - v0), _ass_time(t1 - v0),
                                                                    _ass_text(_wrap(text, 70))))
        path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8-sig")

    _said: dict[str, str] = {}

    @classmethod
    def reassemble(cls, name: str, title: str) -> Path:
        """Refait la vidéo finale (sous-titres, son) depuis les fichiers bruts et le journal d'un enregistrement."""
        data = json.loads((LOGS / (name + "_events.json")).read_text("utf-8"))
        o = data.get("options", {})
        rec = cls(name, title, out=tuple(o.get("out", (OUT_W, OUT_H))), captions=o.get("captions", True),
                  check_align=o.get("check_align", 7), check_margins=tuple(o.get("check_margins", (28, 900))),
                  blur=[tuple(b) for b in o.get("blur", [])], normalize=o.get("normalize", False))
        rec.video_start, rec.checks = data["video_start"], [tuple(c) for c in data["checks"]]
        rec.notes = [tuple(n) for n in data.get("notes", [])]
        rec.started_at, rec.stopped_at = data.get("started_at", rec.video_start), data["stopped_at"]
        rec.audio = type("A", (), {"first_wall": data["audio_start"]})()
        rec._events = data["events"]
        return rec._assemble()

    _events: list | None = None

    def _assemble(self) -> Path:
        if self._events is not None:
            events = self._events
        else:
            events = self.jarvis.events(self.started_at - 5) if self.jarvis and self.jarvis.alive() else []
        # texte des phrases injectées (nom du WAV -> phrase), depuis le cache des voix
        Recorder._said.update(json.loads((VOICES / "index.json").read_text("utf-8")) if (VOICES / "index.json").exists() else {})
        (LOGS / (self.name + "_events.json")).write_text(json.dumps(
            {"video_start": self.video_start, "audio_start": self.audio.first_wall, "started_at": self.started_at,
             "stopped_at": self.stopped_at, "events": events, "checks": self.checks, "notes": self.notes,
             "options": {"out": list(self.out_size), "captions": self.captions, "check_align": self.check_align,
                         "check_margins": list(self.check_margins), "blur": [list(b) for b in self.blur],
                         "normalize": self.normalize}},
            ensure_ascii=False, indent=1), encoding="utf-8")
        fonts = WORK / "fonts"
        if not fonts.exists():
            fonts.mkdir()
            for f in ("segoeui.ttf", "segoeuib.ttf", "seguisym.ttf"):
                shutil.copy(Path(r"C:\Windows\Fonts") / f, fonts / f)
        ass = WORK / (self.name + ".ass")
        self._subtitles(ass, events)
        offset = (self.video_start or self.started_at) - (self.audio.first_wall or self.started_at)
        audio_in = ["-ss", "{:.3f}".format(offset)] if offset >= 0 else ["-itsoffset", "{:.3f}".format(-offset)]
        # zones floutées (noms de groupes, etc.), puis sous-titres
        chain, last = [], "0:v"
        for i, (bx, by, bw, bh) in enumerate(self.blur):
            chain.append("[{l}]split[m{i}][c{i}];[c{i}]crop={w}:{h}:{x}:{y},gblur=sigma=10:steps=3[b{i}];"
                         "[m{i}][b{i}]overlay={x}:{y}[v{i}]".format(l=last, i=i, w=bw, h=bh, x=bx, y=by))
            last = "v{}".format(i)
        chain.append("[{}]subtitles={}:fontsdir=fonts[vout]".format(last, ass.name))
        # musique à bas volume (Spotify à 29 %) : niveau égalisé par fenêtres de 0,25 s, gain limité à x20
        chain.append("[1:a]{}[aout]".format("dynaudnorm=f=250:g=15:m=20:p=0.8" if self.normalize else "anull"))
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(self.raw_video), *audio_in,
               "-i", str(self.raw_audio), "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "[aout]",
               "-c:v", "h264_nvenc", "-preset", "p6", "-cq", "23", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t",
               "{:.2f}".format(self.stopped_at - (self.video_start or self.started_at)), str(self.out)]
        subprocess.run(cmd, cwd=str(WORK), check=True)
        log("  → vidéo :", self.out, "(décalage son {:+.3f} s)".format(offset))
        return self.out


def remember_phrase(text: str, rate: int = 0) -> None:
    """Note le texte de chaque WAV (pour les sous-titres)."""
    idx_path = VOICES / "index.json"
    idx = json.loads(idx_path.read_text("utf-8")) if idx_path.exists() else {}
    idx[os.path.basename(user_wav(text, rate))] = text
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")


_orig_say = Jarvis.say


def _say(self, text: str, rate: int = 0) -> dict:
    remember_phrase(text, rate)
    return _orig_say(self, text, rate)


Jarvis.say = _say


def screenshot(name: str, region=SCREEN) -> Path:
    """Capture PNG d'une zone de l'écran."""
    x, y, w, h = region
    path = CAPTURES / (name + ".png")
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "gdigrab", "-framerate", "1",
                    "-offset_x", str(x), "-offset_y", str(y), "-video_size", "{}x{}".format(w, h), "-i", "desktop",
                    "-frames:v", "1", str(path)], check=True)
    return path
