"""Rassemble les résultats des preuves (journaux d'événements, sorties des consoles) dans _travail/deck_data.json,
et extrait une image par vidéo (captures/NN_....png) : l'image du PowerPoint et du README."""

import json
import re
import subprocess

import lib


def duration(video) -> float:
    info = subprocess.run([lib.FFMPEG, "-hide_banner", "-i", str(video)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def frame(video, t: float, out) -> None:
    subprocess.run([lib.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", "{:.2f}".format(t), "-i",
                    str(video), "-frames:v", "1", str(out)], check=True)


said = json.loads((lib.VOICES / "index.json").read_text("utf-8"))
data = {}
for video in sorted(lib.VIDEOS.glob("[0-9][0-9]_*.mp4")):
    name = video.stem
    log_path = lib.LOGS / (name + "_events.json")
    info = json.loads(log_path.read_text("utf-8")) if log_path.exists() else {"events": [], "checks": []}
    v0 = info.get("video_start") or 0
    dialogue = []
    for e in info["events"]:
        if e["kind"] == "inject":
            dialogue.append({"t": e["t"] - v0, "who": "Vous (voix)", "text": said.get(e["data"]["wav"], "")})
        elif e["kind"] == "typed":
            dialogue.append({"t": e["t"] - v0, "who": "Vous (clavier)", "text": e["data"]})
        elif e["kind"] == "user":
            dialogue.append({"t": e["t"] - v0, "who": "Whisper", "text": e["data"]})
        elif e["kind"] == "step":
            dialogue.append({"t": e["t"] - v0, "who": "Outil", "text": e["data"]})
        elif e["kind"] in ("jarvis", "error"):
            dialogue.append({"t": e["t"] - v0, "who": "Jarvis", "text": e["data"]})
    checks = [{"t": c[0] - v0, "text": c[1]} for c in info["checks"]]
    dur = duration(video)
    poster_t = min(dur - 0.5, (checks[-1]["t"] + 0.8) if checks else dur * 0.6)
    # 07 : la dernière vérification montre le navigateur revenu sur l'agenda ; l'aperçu montre plutôt la vidéo YouTube
    at = next((c["t"] for c in checks if name.startswith("07_") and c["text"].startswith("Pause")), None)
    if at is not None:
        poster_t = at + 0.8
    poster = lib.CAPTURES / (name + ".png")
    frame(video, poster_t, poster)
    small = lib.WORK / (name + "_poster.jpg")  # aperçu léger pour le PowerPoint
    subprocess.run([lib.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(poster), "-vf",
                    "scale=1720:-1", "-q:v", "3", str(small)], check=True)
    data[name] = {"video": str(video), "poster": str(poster), "poster_small": str(small),
                  "duration": round(dur, 1), "checks": checks,
                  "dialogue": dialogue, "size_mb": round(video.stat().st_size / 1e6, 1)}
    print(name, round(dur), "s", len(checks), "vérifications")

for name in ("11_tests_unitaires", "12_benchmark_agent", "13_mesures", "03_securite_hors_ligne"):
    p = lib.LOGS / (name + ".txt")
    if p.exists():
        data["console_" + name] = p.read_text("utf-8", "replace")

(lib.WORK / "deck_data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("→", lib.WORK / "deck_data.json")
