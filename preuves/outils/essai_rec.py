"""Essai de l'enregistrement (Jarvis déjà lancé par smoke.py)."""
import lib

j = lib.Jarvis()
assert j.alive()
bd = lib.Backdrop()
bd.show("Essai d'enregistrement", ["Synchro son / vidéo", "Sous-titres"])
j.place()
with lib.Recorder("_essai", "Essai : synchro et sous-titres", j) as rec:
    j.ask("Ok Jarvis, quelle heure est-il ?")
    rec.check("Réponse reçue")
bd.close()
