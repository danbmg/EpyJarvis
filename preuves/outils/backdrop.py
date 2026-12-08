"""Fond de scène des enregistrements : plein écran sur l'écran principal, sombre, avec le titre du test.
Lit un fichier JSON {title, lines, raise} toutes les 300 ms ; « raise » qui change ramène le fond au premier plan."""

import ctypes
import json
import sys
import tkinter as tk
from pathlib import Path

ctypes.windll.shcore.SetProcessDpiAwareness(2)
STATE = Path(sys.argv[1])
BG, ACCENT, DIM, TEXT = "#0a0e17", "#00d4ff", "#6b7a94", "#e0e6f0"

root = tk.Tk()
root.title("Preuves Jarvis")
root.configure(bg=BG)
root.overrideredirect(True)
root.geometry("3440x1440+0+0")

tk.Label(root, text="J.A.R.V.I.S  —  preuves de fonctionnement", font=("Segoe UI", 22, "bold"),
         fg=DIM, bg=BG).place(x=40, y=1250)
note = ("Voix de l'utilisateur : synthèse Windows (Hortense) injectée à la place du micro.  "
        "Tout le reste est réel : Silero + Whisper, Qwen3 8B (Ollama), outils, voix Piper.")
tk.Label(root, text=note, font=("Segoe UI", 15), fg=DIM, bg=BG).place(x=40, y=1310)
title = tk.Label(root, text="", font=("Segoe UI", 44, "bold"), fg=ACCENT, bg=BG, justify="left")
title.place(x=40, y=560)   # sous la zone des vérifications incrustées en haut de la vidéo
body = tk.Label(root, text="", font=("Segoe UI", 24), fg=TEXT, bg=BG, justify="left")
body.place(x=40, y=690)
last = {"raise": None}


def poll():
    try:
        data = json.loads(STATE.read_text("utf-8"))
        title.configure(text=data.get("title", ""))
        body.configure(text="\n".join("•  " + line for line in data.get("lines", [])))
        if data.get("raise") != last["raise"]:
            last["raise"] = data.get("raise")
            # Toujours au premier plan un instant : sinon Windows le laisse derrière la fenêtre active (VS Code et
            # la conversation se retrouvaient filmés). Relâché ensuite pour que la console et Jarvis passent devant.
            root.attributes("-topmost", True)
            root.lift()
            root.focus_force()
            root.after(400, lambda: root.attributes("-topmost", False))
    except (OSError, ValueError):
        pass
    root.after(300, poll)


poll()
root.mainloop()
