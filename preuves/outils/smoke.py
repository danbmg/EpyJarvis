"""Essai rapide du harnais (sans enregistrement)."""
import sys
import time

import lib

j = lib.Jarvis()
j.launch(lib.LOGS / "smoke_events.jsonl")
lib.log("harnais en ligne, chargement...")
j.ready(180)
lib.log("prêt")
j.place()
for phrase in sys.argv[1:] or ["Ok Jarvis, quelle heure est-il ?"]:
    j.ask(phrase)
time.sleep(1)
