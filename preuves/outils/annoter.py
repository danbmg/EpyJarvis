"""Remonte une prise depuis ses fichiers bruts avec des encarts explicatifs, vers videos/_echecs/ (prises ratées
conservées comme preuves des défauts trouvés).

    python annoter.py <nom> <nom_de_sortie> "<titre>" "<texte d'une réplique de Jarvis>=<encart>" ...
"""
import json
import shutil
import sys

import lib


def main() -> None:
    name, out_name, title, *pairs = sys.argv[1:]
    path = lib.LOGS / (name + "_events.json")
    data = json.loads(path.read_text("utf-8"))
    backup = path.read_text("utf-8")
    for pair in pairs:
        said, note = pair.split("=", 1)
        t = next(e["t"] for e in data["events"] if e.get("kind") == "jarvis" and said in str(e.get("data")))
        data["notes"] = data.get("notes", []) + [[t, t + 12, note]]
        data["checks"] = [c for c in data["checks"] if not (t - 1 < c[0] < t + 6 and c[1].startswith("Actions"))]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    if out_name == name:  # même nom : la prise reste la vidéo officielle, encarts compris
        lib.Recorder.reassemble(name, title)
        return
    try:
        out = lib.Recorder.reassemble(name, title)
        (lib.VIDEOS / "_echecs").mkdir(exist_ok=True)
        shutil.move(str(out), str(lib.VIDEOS / "_echecs" / (out_name + ".mp4")))
        shutil.copy(str(path), str(lib.LOGS / ("_echec_" + out_name + "_events.json")))
    finally:
        path.write_text(backup, "utf-8")


if __name__ == "__main__":
    main()
