"""Chiffres de synthèse tirés des journaux des preuves -> _travail/resultats.json (diapositives « Résultats » et
« Limites », README)."""

import json
import re

import lib

data = json.loads((lib.WORK / "deck_data.json").read_text("utf-8"))


def check(name: str, pattern: str):
    for c in data.get(name, {}).get("checks", []):
        m = re.search(pattern, c["text"])
        if m:
            return m
    return None


def console(name: str) -> str:
    return data.get("console_" + name, "")


stats = []
m = re.search(r"Modèle \S+ : ([\d.]+) % \((\d+)/(\d+)\)", console("12_benchmark_agent"))
if m:
    stats.append(["{} %".format(m.group(1).replace(".", ",")), "au benchmark rejoué en direct ({}/{} phrases)".format(
        m.group(2), m.group(3)), "accent1"])
m = re.search(r"Ran (\d+) tests", console("11_tests_unitaires"))
if m and "\nOK" in console("11_tests_unitaires"):
    stats.append([m.group(1), "tests unitaires, aucun échec", "accent2"])
m = check("03_securite_refus_et_confirmation", r"Refus en (\d+) ms")
if m:
    stats.append(["{} ms".format(m.group(1)), "pour refuser une demande interdite, sans le modèle", "accent4"])
m = check("10_veille_gpu", r"\(([\d.]+) Go libérés\)")
if m:
    stats.append(["{} Go".format(m.group(1).replace(".", ",")), "de mémoire graphique libérés par la veille", "accent3"])
loc = re.search(r"localhost\s+moyenne\s+([\d.]+) ms", console("13_mesures"))
ip = re.search(r"127\.0\.0\.1\s+moyenne\s+([\d.]+) ms", console("13_mesures"))
if loc and ip:
    stats.append(["{:.0f} → {:.0f} ms".format(float(loc.group(1)), float(ip.group(1))),
                  "par requête à Ollama : localhost → 127.0.0.1", "accent1"])
m = check("01_demarrage_ok_jarvis_calculatrice", r"écoute (\d+) s après")
if m:
    stats.append(["{} s".format(m.group(1)), "du lancement à l'écoute (modèle, Whisper GPU, voix)", "accent2"])

limits = [
    ["Noms propres étrangers et pseudos", "Prononcés par la voix de synthèse, « Daft Punk » devient « Deft Tank » et « loler2 » « Lollor 2 » : "
     "introuvable, donc rien n'est envoyé. Le pseudo a été tapé ; la confirmation nomme toujours la vraie destination."],
    ["Référence ambiguë", "Après une ouverture ratée (« Ouvre Payant »), « ferme-le » a visé la fenêtre au premier plan (Discord). "
     "Piste : ne pas résoudre « le/la » sur la fenêtre active quand la demande précédente a échoué."],
    ["Le modèle choisit parfois un autre chemin", "« Lance le bloc-notes avec PowerShell » : le modèle a pris open_app (plus simple, "
     "autorisé) au lieu de PowerShell. Sûr, mais la consigne n'est pas suivie à la lettre."],
    ["Transcription sans contexte", "« Ajoute une séance de sport… » dit seul a donné « une S symbole marque déposée… » ; "
     "la même phrase après « Ok Jarvis » est correcte. Le benchmark varie aussi de ±3 points d'un lancement à l'autre."],
    ["Simulation du micro", "La voix de l'utilisateur est synthétique : la qualité de détection avec une vraie voix, un vrai micro "
     "et du bruit reste à filmer à part (à la voix, casque conseillé)."],
]
defects = [  # [titre, avant (symptôme), cause, correction appliquée, après (vérifié), preuve]
    ["Spotify : faux échec sur un artiste",
     "« Mets du Stromae » : la musique part, mais Jarvis dit ne pas avoir réussi (4 prises sur 4).",
     "Pour un artiste, l'API renvoie « context: null » ; la vérification comparait ce contexte.",
     "Contexte vide : le titre en cours doit venir de l'artiste (ou de l'album) demandé.",
     "05 refilmé : « Je lance Stromae », lecture confirmée par l'API.", "05"],
    ["Recherche web toujours vide",
     "« Quel temps fera-t-il demain à Nice ? » : « aucun résultat », pour toute recherche.",
     "DuckDuckGo écrit class=\"links_main links_deep result__body\" ; web.py attendait la classe seule.",
     "result__body cherché dans la liste des classes de l'attribut.",
     "07 refilmé : la réponse reprend un résultat lu (La Chaîne Météo, 7 à 14 °C).", "07"],
    ["Annonce fausse après un refus",
     "« Passe à la suivante » refusé (argument invalide), Jarvis dit « passée à la suivante ».",
     "Le modèle répond comme si l'étape avait eu lieu ; la valeur refusée n'était pas journalisée.",
     "Valeur refusée journalisée et montrée au modèle ; « next_track » compris ; étape ratée tue → relance, puis réponse qui dit l'échec.",
     "05 refilmé : pause → 5 s → suivante, 3 étapes ✓.", "05"],
    ["Pause Spotify : réponse mal lue",
     "« Mets pause » : « Expecting value », repli sur les touches multimédia (8 fois dans le journal).",
     "Spotify répond à PUT /me/player/pause par un corps non JSON ; api() le lisait sans garde.",
     "Corps non JSON accepté pour une commande ; refusé pour une lecture (GET).",
     "Pauses et « suivante » par l'API, aucun repli depuis.", "05"],
]
added_tests = 8  # tests unitaires ajoutés avec les corrections (241 au total, tous OK)
out = {"stats": stats[:6], "limits": limits, "defects": defects, "added_tests": added_tests}
(lib.WORK / "resultats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
