"""Remonte une vidéo depuis ses fichiers bruts en changeant des options de montage (flou, son), sans refaire le test.

    python remonter.py <nom> "<titre>" [blur=brave] [normalize]
"""
import json
import sys

import lib
from scenarios import BRAVE_BLUR


def main() -> None:
    name, title, *opts = sys.argv[1:]
    path = lib.LOGS / (name + "_events.json")
    data = json.loads(path.read_text("utf-8"))
    o = data.setdefault("options", {})
    if "blur=brave" in opts:
        o["blur"] = [list(b) for b in BRAVE_BLUR]
    if "normalize" in opts:
        o["normalize"] = True
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    lib.Recorder.reassemble(name, title)


if __name__ == "__main__":
    main()
