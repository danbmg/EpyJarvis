"""Contrôle d'une vidéo : planche d'images (une toutes les N s) et niveau sonore par seconde."""
import subprocess
import sys

import numpy as np

import lib

video = lib.VIDEOS / (sys.argv[1] + ".mp4")
out = sys.argv[2]
every = float(sys.argv[3]) if len(sys.argv) > 3 else 5
import re  # noqa: E402

info = subprocess.run([lib.FFMPEG, "-hide_banner", "-i", str(video)], capture_output=True, text=True).stderr
h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
dur = int(h) * 3600 + int(m) * 60 + float(s)
n = max(1, int(dur // every))
cols = 3
rows = (n + cols - 1) // cols
subprocess.run([lib.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-vf",
                "fps=1/{},scale=860:-1,tile={}x{}".format(every, cols, rows), "-frames:v", "1", out], check=True)
raw = subprocess.run([lib.FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(video), "-ac", "1", "-ar", "8000",
                      "-f", "s16le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
levels = [np.abs(a[i:i + 8000]).mean() for i in range(0, len(a), 8000)]
print("durée {:.1f} s ; son par seconde (moyenne x1000) :".format(dur))
print(" ".join("{}:{:.0f}".format(i, l * 1000) for i, l in enumerate(levels)))
