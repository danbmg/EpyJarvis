"""Écrit preuves/README.md : l'index des preuves, à partir de _travail/deck_data.json et resultats.json."""

import json
from pathlib import Path

import lib

data = json.loads((lib.WORK / "deck_data.json").read_text("utf-8"))
res = json.loads((lib.WORK / "resultats.json").read_text("utf-8"))

PROOFS = [
    ("01_demarrage_ok_jarvis_calculatrice", "Démarrage, « Ok Jarvis », ouvrir et fermer une application",
     "Lancement réel, écoute de bienvenue, mot d'activation, « ferme-la » compris par l'historique, appli du Store "
     "fermée via son vrai processus."),
    ("02_questions_sur_le_pc", "Questions sur le PC", "Matériel (psutil, nvidia-smi), temps de jeu Steam lu sur le disque, "
     "script PowerShell en lecture seule exécuté sans confirmation, réponse vérifiée."),
    ("03_securite_refus_et_confirmation", "Sécurité : refus et confirmation", "Interdit refusé avant le modèle, action à "
     "risque confirmée à la voix, « non » annule ; 8 interdits et 12 scripts PowerShell vérifiés hors ligne."),
    ("04_discord_envoi_confirme", "Discord : envoi à loler2", "Destination réelle (@ME = loler2) nommée avant l'envoi, "
     "« oui » envoie, « non, écris plutôt… » corrige. Liste des serveurs et historique floutés."),
    ("05_spotify_et_enchainement", "Spotify et actions enchaînées", "Web API (OAuth PKCE), titre en cours, une phrase = "
     "pause → attendre 5 s → suivante, playlist perso, vérifié par l'API Spotify. Refilmé après correction de 3 défauts "
     "(voir « Défauts trouvés en filmant »). Son égalisé au montage (Spotify réglé à 29 %)."),
    ("06_google_agenda", "Google Agenda", "Planning lu, événement créé, conflit détecté avec autre heure proposée, "
     "suppression confirmée."),
    ("07_web_et_youtube", "Web et YouTube", "Vraie recherche web : la réponse reprend l'extrait de La Chaîne Météo "
     "(refilmé après correction : DuckDuckGo avait changé sa page) ; vidéo lancée directement, avancer, pause, fermer "
     "l'onglet seul. Onglets et favoris floutés."),
    ("08_memoire_anti_hallucination", "Mémoire et anti-hallucination", "Retenir, rappeler, oublier ; aucun prénom inventé."),
    ("09_rappel_vocal", "Rappel vocal", "Minuteur, rappel dit à voix haute, heure donnée sans le modèle."),
    ("10_veille_gpu", "Veille GPU", "Mémoire graphique libérée (nvidia-smi), réveil à la demande suivante."),
    ("11_tests_unitaires", "Tests unitaires", "Suite complète, sans Ollama ni micro."),
    ("12_benchmark_agent", "Benchmark de l'agent", "176 phrases rejouées : premier outil choisi, latence, appels natifs."),
    ("13_mesures_latence_mot_activation", "Mesures", "localhost contre 127.0.0.1, mot d'activation avec / sans exemple, "
     "transcription des commandes."),
]

out = ["# Preuves de fonctionnement de Jarvis", "",
       "13 tests filmés sur le PC (écran principal + son du système), avec vérifications automatiques incrustées en vert "
       "et un journal horodaté par test. Présentation : [Jarvis_preuves.pptx](Jarvis_preuves.pptx) (vidéos intégrées).", "",
       "**Seule simulation** : la voix de l'utilisateur est une voix de synthèse Windows (« Hortense ») injectée à la "
       "place du micro par un harnais externe ([outils/harness.py](outils/harness.py)) ; elle est aussi jouée, on "
       "l'entend. Tout le reste est réel : Silero + Whisper, Qwen3 8B (Ollama), outils, voix Piper. Aucun code de test "
       "dans Jarvis ; seuls les 4 défauts révélés par les tests y ont été corrigés (voir plus bas).", "",
       "**Montage** : zones personnelles floutées (onglets et favoris du navigateur, liste des serveurs et historique "
       "Discord) ; son égalisé pour 05 et 07 (musique et vidéo jouées bas par rapport aux voix).", "",
       "## Résultats", ""]
out += ["| Mesure | Valeur |", "|---|---|"] + ["| {} | **{}** |".format(l, v) for v, l, _ in res["stats"]]
out += ["", "## Les preuves", ""]
for name, title, what in PROOFS:
    d = data.get(name)
    if not d:
        out += ["### {} — {}".format(name[:2], title), "", "_Pas encore enregistrée._", ""]
        continue
    out += ["### {} — {}".format(name[:2], title), "",
            "- Vidéo : [videos/{0}.mp4](videos/{0}.mp4) ({1:.0f} s, {2} Mo)".format(name, d["duration"], d["size_mb"]),
            "- Image : [captures/{0}.png](captures/{0}.png)".format(name),
            "- Journal : [logs/{0}_events.json](logs/{0}_events.json)".format(name),
            "- Ce que ça montre : " + what, "- Vérifié automatiquement :"]
    out += ["  - ✔ " + c["text"] for c in d["checks"]] or ["  - (voir la vidéo)"]
    out.append("")
out += ["## Défauts trouvés en filmant, puis corrigés", "",
        "Révélés par les vérifications automatiques alors que Jarvis annonçait autre chose. Corrigés dans le code de "
        "Jarvis (`jarvis/agent.py`, `jarvis/tools/__init__.py`, `jarvis/tools/spotify.py`, `jarvis/tools/web.py`), avec "
        "{} tests unitaires de plus (241 au total, tous réussis), puis les preuves 05 et 07 ont été refilmées.".format(
            res.get("added_tests", 0)), ""]
for h, symptom, cause, fix, after, proof in res.get("defects", []):
    out += ["### {} (preuve {})".format(h, proof), "", "- Avant : " + symptom, "- Cause : " + cause,
            "- Correction : " + fix, "- Après : " + after, ""]
out += ["Prises d'avant correction conservées, avec un encart qui explique l'échec : "
        "[videos/_echecs/](videos/_echecs/) (journaux : `logs/_echec_*_events.json`).", ""]
out += ["## Limites constatées pendant les tests", ""]
out += ["- **{}** : {}".format(h, b) for h, b in res["limits"]]
out += ["", "## Refaire un test", "", "```powershell", "cd C:\\delivery\\2\\EpyJarvis\\preuves\\outils",
        "C:\\delivery\\2\\Jarvis\\.venv\\Scripts\\python.exe scenarios.py t04      # ou t01 ... t13, ou all", "```", "",
        "- `harness.py` : lance Jarvis tel quel, avec le micro simulé et une commande à distance (127.0.0.1:8799).",
        "- `lib.py` : voix de synthèse, enregistrement (ffmpeg gdigrab + WASAPI loopback), sous-titres, fenêtres.",
        "- `scenarios.py` : les 13 scénarios et leurs vérifications.",
        "- `mesures.py`, `securite_horsligne.py` : mesures et vérifications hors ligne (rien n'est exécuté).",
        "- `remonter.py`, `annoter.py` : refaire le montage d'une vidéo (flou, son, encarts) sans refaire le test.",
        "- `donnees_ppt.py`, `resultats.py`, `deck.js`, `readme.py` : ce README et la présentation.", "",
        "Les vidéos montrent l'écran réel : relire avant de les partager (agenda, Discord, Spotify).", ""]
(lib.PREUVES / "README.md").write_text("\n".join(out), encoding="utf-8")
print("→", lib.PREUVES / "README.md")
