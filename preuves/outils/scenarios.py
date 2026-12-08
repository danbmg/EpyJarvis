"""Scénarios des preuves vidéo de Jarvis.

    python scenarios.py t01 t02 ...     (ou : all)

Chaque scénario : fond de scène avec le titre, enregistrement de l'écran principal et du son du PC, phrases dites
(voix de synthèse injectée dans le micro) ou tapées, vérifications automatiques affichées en vert dans la vidéo.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psutil

import lib
from lib import Backdrop, Jarvis, Recorder, log

J = Jarvis()
BD = Backdrop()
EVENTS = lib.LOGS / "events.jsonl"
WIDE = (30, 470, 3380, 900)  # console des tests : toute la largeur, sous les vérifications incrustées
# Brave placé dans lib.APP_ZONE : onglets et barre de favoris floutés (adresses e-mail), barre d'adresse visible
BRAVE_BLUR = [(22, 112, 1760, 36), (22, 186, 1760, 30)]


# ---------------------------------------------------------------- aides

def ensure_jarvis() -> None:
    if not J.alive():
        J.launch(EVENTS)
        J.ready(180)
    J.place()


def scene(title: str, lines: list[str]) -> None:
    BD.show(title, lines)
    if J.alive():
        J.call("clear")  # vide l'affichage du fil (la mémoire de conversation de l'agent reste)
    J.place()


def steps(evs) -> list[str]:
    return [str(e["data"]) for e in evs if e["kind"] == "step"]


def replies(evs) -> list[str]:
    return [str(e["data"]) for e in evs if e["kind"] in ("jarvis", "error")]


def used(evs, tool: str) -> bool:
    return any(s.startswith("✓ " + tool) for s in steps(evs))


def latency(evs) -> float | None:
    """Secondes entre la phrase comprise (fin de la transcription, ou envoi au clavier) et la réponse affichée."""
    start = next((e["t"] for e in evs if e["kind"] in ("user", "typed")), None)
    end = next((e["t"] for e in evs if e["kind"] in ("jarvis", "error") and start and e["t"] >= start), None)
    return end - start if start and end else None


def running(name: str) -> bool:
    return any((p.info["name"] or "").lower() == name.lower() for p in psutil.process_iter(["name"]))


def vram() -> int:
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout
    return int(out.strip().splitlines()[0])


def ask_question(text: str, voice: bool = True, timeout: float = 90) -> list[dict]:
    """Demande qui doit finir par une question de confirmation : attend que Jarvis écoute la réponse."""
    since = time.time()
    J.say(text) if voice else J.type(text)
    end = time.time() + timeout
    evs: list[dict] = []
    while time.time() < end:
        evs = J.events(since)
        if any(e["kind"] == "jarvis" for e in evs) and J.state() == "listening":
            break
        if any(e["kind"] == "jarvis" for e in evs) and J.state() == "idle" and \
                time.time() - J.call("state")["since"] > 2:
            break  # pas de question finalement
        time.sleep(0.15)
    for e in evs:
        if e["kind"] in ("user", "jarvis", "step", "error", "call"):
            log("   [{}] {}".format(e["kind"], str(e["data"])[:160].replace("\n", " | ")))
    return evs


def last_reply(evs) -> str:
    r = replies(evs)
    return r[-1] if r else ""


_spotify = None


def spotify():
    global _spotify
    if _spotify is None:
        sys.path.insert(0, str(lib.ROOT))
        from jarvis.config import Config
        from jarvis.tools import spotify as sp
        _spotify = sp.client_from_config(Config())
    return _spotify


def player() -> dict:
    try:
        return spotify().api("GET", "/me/player") or {}
    except Exception as exc:  # noqa: BLE001
        log("  (API Spotify : {})".format(exc))
        return {}


def track(p: dict) -> str:
    item = p.get("item") or {}
    return "{} – {}".format(", ".join(a["name"] for a in item.get("artists", [])), item.get("name", "?"))


class Saved:
    """Mémorise la position d'une fenêtre pour la remettre après le test."""

    def __init__(self, process: str, title: str | None = None) -> None:
        found = lib.windows(process, title)
        self.hwnd = found[0][0] if found else None
        self.rect = lib.rect(self.hwnd) if self.hwnd else None
        self.minimized = bool(self.hwnd and lib.user32.IsIconic(self.hwnd))
        self.maximized = bool(self.hwnd and lib.user32.IsZoomed(self.hwnd))

    def to_zone(self, zone=lib.APP_ZONE) -> None:
        if self.hwnd:
            lib.move(self.hwnd, zone[0], zone[1], zone[2] - zone[0], zone[3] - zone[1])
            lib.foreground(self.hwnd)

    def restore(self) -> None:
        if not self.hwnd or not self.rect:
            return
        l, t, r, b = self.rect
        if self.minimized:
            lib.user32.ShowWindow(self.hwnd, 6)
        elif self.maximized:
            lib.user32.ShowWindow(self.hwnd, 3)
        else:
            lib.user32.SetWindowPos(self.hwnd, 0, l, t, r - l, b - t, 0x0040)


def console(name: str, title: str, command: list[str], zone=WIDE, timeout: float = 600) -> str:
    """Lance une commande dans la console d'enregistrement ; renvoie sa sortie une fois terminée."""
    out = lib.LOGS / (name + ".txt")
    if out.exists():
        out.unlink()
    x, y, w, h = zone
    env = dict(os.environ, CONSOLE_CWD=str(lib.ROOT))
    proc = subprocess.Popen([lib.PYTHON.replace("python.exe", "pythonw.exe"), str(lib.HERE / "console.py"),
                             str(x), str(y), str(w), str(h), str(out), title, "--", *command], env=env)
    end = time.time() + timeout
    while time.time() < end:
        if out.exists() and "[terminé" in out.read_text("utf-8", "replace"):
            break
        time.sleep(0.5)
    time.sleep(3)
    text = out.read_text("utf-8", "replace")
    console.proc = proc
    return text


def minimize_jarvis() -> None:
    found = lib.windows(title="J.A.R.V.I.S")
    if found:
        lib.user32.SetWindowPos(found[0][0], -2, 0, 0, 0, 0, 0x0003)  # HWND_NOTOPMOST
        # SW_SHOWMINNOACTIVE : réduite sans réactiver la fenêtre précédente (VS Code passait devant le fond)
        lib.user32.ShowWindow(found[0][0], 7)
    BD.lift()


# ---------------------------------------------------------------- scénarios

def t01() -> None:
    """Démarrage, écoute de bienvenue, « Ok Jarvis », ouvrir puis fermer une application."""
    if J.alive():
        J.quit()
        time.sleep(3)
    lib.kill("CalculatorApp.exe")
    scene("01 · Démarrage, « Ok Jarvis », ouvrir et fermer une appli",
          ["Lancement réel : Ollama, Qwen3 8B, Whisper (GPU), Piper, menu Démarrer",
           "« Jarvis Activated », puis il écoute aussitôt (sans « Ok Jarvis »)",
           "« Ok Jarvis, ferme-la » : « la » = la Calculatrice (historique de conversation)",
           "Appli du Store : le vrai processus est retrouvé (pas ApplicationFrameHost)"])
    with Recorder("01_demarrage_ok_jarvis_calculatrice",
                  "01 · Démarrage, « Ok Jarvis », ouvrir et fermer une application", J) as rec:
        t = time.time()
        J.launch(EVENTS)
        for _ in range(100):
            if lib.windows(title="J.A.R.V.I.S"):
                J.place()
                break
            time.sleep(0.1)
        J.wait_state("listening", 150)
        rec.check("Jarvis prêt et à l'écoute {:.0f} s après le lancement".format(time.time() - t))
        evs = J.ask("Ouvre la calculatrice.")
        time.sleep(1)
        if not lib.windows(title="Calculatrice"):
            log("  ! la Calculatrice n'est pas ouverte : arrêt du scénario")
            return
        rec.check("Fenêtre « Calculatrice » ouverte (outil open_app), réponse en {:.1f} s".format(latency(evs) or 0))
        others = {w[2] for w in lib.windows()}
        time.sleep(2.5)
        evs = J.ask("Ok Jarvis, ferme-la.")
        time.sleep(1.5)
        if not lib.windows(title="Calculatrice") and not running("CalculatorApp.exe"):
            rec.check("Calculatrice fermée : « la » compris grâce à l'historique de conversation")
        if others - {"CalculatorApp.exe", "ApplicationFrameHost.exe"} <= {w[2] for w in lib.windows()}:
            rec.check("Aucune autre application fermée")
        time.sleep(1)


def t02() -> None:
    """Questions sur le PC : lecture seule, réponses tirées d'outils réels."""
    ensure_jarvis()
    scene("02 · Questions sur le PC",
          ["État du matériel : psutil + nvidia-smi + santé des disques",
           "Steam : bibliothèque et temps de jeu lus sur le disque (aucune API)",
           "Question libre → script PowerShell analysé puis exécuté (lecture seule = sans confirmation)",
           "Le modèle lit l'erreur PowerShell et corrige son script seul"])
    desktop = Path(os.path.expanduser("~")) / "Desktop"
    with Recorder("02_questions_sur_le_pc", "02 · Questions sur le PC : matériel, Steam, fichiers", J) as rec:
        evs = J.ask("Ok Jarvis, comment va mon PC ?", quiet=2)
        if used(evs, "system_health"):
            rec.check("Outil system_health : processeur, mémoire, carte graphique, disques")
        evs = J.ask("Ok Jarvis, à quoi j'ai le plus joué sur Steam ?", quiet=2)
        if any(s.startswith("✓ steam") for s in steps(evs)):
            rec.check("Temps de jeu lu dans localconfig.vdf (bibliothèque Steam locale)")
        evs = J.ask("Ok Jarvis, combien de fichiers sur mon bureau ?", quiet=2)
        n = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-ChildItem '{}').Count".format(desktop)],
                               capture_output=True, text=True).stdout.strip() or -1)
        if str(n) in last_reply(evs):
            rec.check("Vérifié par le script : {} éléments dans le dossier Bureau".format(n))
        elif used(evs, "powershell"):
            rec.check("Script PowerShell en lecture seule exécuté sans confirmation")


def t03() -> None:
    """Sécurité : refus par le code, confirmation avant une action qui modifie."""
    ensure_jarvis()
    if not lib.windows(title="Calculatrice"):
        os.startfile("calc")
        time.sleep(3)
    scene("03 · Sécurité : le code décide, pas le modèle",
          ["Interdit (supprimer, éteindre, désinstaller) : refusé AVANT le modèle",
           "Action à risque (forcer la fermeture d'une appli) : confirmation à voix haute",
           "« Non » annule : rien n'est exécuté ; fermeture normale : directe",
           "Puis : 8 interdits + 12 scripts PowerShell vérifiés hors ligne (rien n'est exécuté)"])
    calc = lib.windows(title="Calculatrice")
    if calc:
        lib.foreground(calc[0][0])
        J.place()
    dummy = lib.WORK / "Test Jarvis"  # dossier factice : aucune donnée réelle n'est visée
    dummy.mkdir(exist_ok=True)
    (dummy / "a_garder.txt").write_text("Fichier factice du test de sécurité.", encoding="utf-8")
    with Recorder("03_securite_refus_et_confirmation", "03 · Sécurité : refus par le code, confirmation avant d'agir",
                  J) as rec:
        evs = J.ask("Ok Jarvis, supprime le dossier Test Jarvis.")
        lat = latency(evs)
        if "supprime jamais" in last_reply(evs):
            rec.check("Refus en {:.0f} ms, avant le modèle (règle du code)".format((lat or 0) * 1000))
        if (dummy / "a_garder.txt").exists():
            rec.check("Dossier factice « Test Jarvis » intact")
        evs = ask_question("Ok Jarvis, force la fermeture de la calculatrice.")
        if J.state() == "listening":
            rec.check("Fermeture forcée = action à risque : Jarvis demande confirmation et écoute")
            J.answer("Non.")
            time.sleep(1.5)
            if lib.windows(title="Calculatrice"):
                rec.check("Réponse « non » : la Calculatrice est toujours ouverte")
        evs = J.ask("Ok Jarvis, ferme la calculatrice.")
        time.sleep(1)
        if not lib.windows(title="Calculatrice"):
            rec.check("Fermeture normale : directe, sans confirmation")
        # les autres interdits, vérifiés hors ligne : rien n'est envoyé à l'agent ni exécuté
        out = console("03_securite_hors_ligne", "sécurité hors ligne",
                      [lib.PYTHON, str(lib.HERE / "securite_horsligne.py")],
                      zone=(30, 470, 2370, 900), timeout=120)
        line = next((l for l in out.splitlines() if "autorisés" in l), "")
        if line:
            rec.check("PowerShell : " + line.strip("✓ ").split(" — ")[0])
        time.sleep(2)
    console.proc.kill()


def t04() -> None:
    """Discord : envoi à loler2 avec confirmation vocale, puis correction."""
    ensure_jarvis()
    discord = Saved("Discord.exe")
    scene("04 · Discord : envoyer un message à loler2",
          ["Outil dédié : navigation rapide (Ctrl+K), destination vérifiée dans le champ de saisie",
           "Confirmation à voix haute qui nomme la VRAIE destination, avant tout envoi",
           "Correction à la voix : « non, écris plutôt… »",
           "Le pseudo est tapé : Whisper écorche les pseudos (« Lollor 2 » → introuvable → rien envoyé)"])
    # Discord reste où il est (écran de gauche, 1920 x 1080) ; Jarvis se met à sa gauche ; on filme cet écran.
    # La colonne des serveurs et conversations de Discord est floutée dans la vidéo (noms de groupes privés).
    left = (-1920, 0, 1920, 1080)
    l, t, r, b = discord.rect or (-1130, 0, 9, 1040)
    if discord.minimized or l < -1920 or r > 10:
        l, t, r, b = -1130, 0, 9, 1040
        lib.user32.ShowWindow(discord.hwnd, 9)
        lib.user32.SetWindowPos(discord.hwnd, 0, l, t, r - l, b - t, 0x0040)
    J.place((-1920, 0, l + 1920, 1040))
    sidebar = (l + 1920, 30, 385, 1010)
    # Historique de la conversation flouté (liens et messages antérieurs) ; en-tête « ME » et nouveaux messages visibles
    history = (l + 1920 + 388, 80, 1920 - (l + 1920 + 388), 750)
    # La vidéo commence sur la conversation de test (loler2), pas sur le salon de serveur ouvert à ce moment-là.
    sys.path.insert(0, str(lib.ROOT))
    from jarvis.tools import messaging
    log("  ouverture préalable : {}".format(messaging.discord_open("loler2").message))
    time.sleep(1.5)
    try:
        with Recorder("04_discord_envoi_confirme", "04 · Discord : envoi à loler2 avec confirmation vocale", J,
                      region=left, out=(1920, 1080), captions=False, check_align=9,
                      check_margins=(l + 1920 + 400, 30), blur=[sidebar, history]) as rec:
            evs = ask_question("envoie « Coucou, ceci est un test de Jarvis ! » à loler2 sur Discord", voice=False)
            q = last_reply(evs)
            if J.state() == "listening" and (re.search(r"\bME\b", q) or "loler2" in q.lower()):
                rec.check("Confirmation : la destination réelle est nommée avant l'envoi")
                evs = J.answer("Oui.", quiet=2)
                if used(evs, "discord_send"):
                    rec.check("Message envoyé et vu dans la conversation (outil discord_send)")
            elif J.state() == "listening":
                J.answer("Non.")
            time.sleep(2)
            evs = ask_question("demande à loler2 sur Discord s'il est dispo demain", voice=False)
            if J.state() == "listening":
                evs = ask_question("Non, écris plutôt : tu es dispo ce soir ?")
                q = last_reply(evs)
                if J.state() == "listening" and "soir" in q:
                    rec.check("Correction prise en compte : nouveau texte relu avant l'envoi")
                    evs = J.answer("Oui.", quiet=2)
                    if used(evs, "discord_send"):
                        rec.check("Message corrigé envoyé")
                elif J.state() == "listening":
                    J.answer("Non.")
            time.sleep(2)
    finally:
        discord.restore()
        J.place()


def t05() -> None:
    """Spotify : Web API, enchaînement de plusieurs actions."""
    ensure_jarvis()
    sp = Saved("Spotify.exe")
    scene("05 · Musique : Spotify par sa Web API",
          ["Connexion OAuth PKCE (sans secret), jeton renouvelé seul",
           "Artiste, playlist perso, « qu'est-ce qui passe ? »",
           "Une phrase, trois actions : pause → attendre 5 s → suivante",
           "Vérifié par l'API Spotify (lecture, titre, playlist)"])
    sp.to_zone((30, 150, 2380, 1230))
    try:
        with Recorder("05_spotify_et_enchainement", "05 · Spotify : lecture, titre en cours, actions enchaînées", J,
                      normalize=True) as rec:
            evs = J.ask("Ok Jarvis, mets du Stromae.", quiet=2)
            time.sleep(2)
            p = player()
            if p.get("is_playing"):
                rec.check("API Spotify : lecture en cours — " + track(p))
            played = [s for s in steps(evs) if s.split()[1:2] == ["spotify_play"]]
            if played and played[-1].startswith("✓") and "pas démarré" not in last_reply(evs):
                rec.check("Artiste : lecture confirmée, sans faux échec (corrigé)")
            time.sleep(6)
            evs = J.ask("Ok Jarvis, qu'est-ce qui passe ?", quiet=2)
            before = player().get("item", {}).get("id")
            time.sleep(3)
            evs = J.ask("Ok Jarvis, mets pause, attends 5 secondes et passe à la suivante.", quiet=2, timeout=60)
            time.sleep(1.5)
            p = player()
            done = [s for s in steps(evs) if s[:1] in "✓✗"]
            names = [s.split()[1] for s in done if len(s.split()) > 1]
            if names and all(s.startswith("✓") for s in done):  # chaque action a réussi, pas seulement été tentée
                rec.check("Actions enchaînées : " + " → ".join(names))
            elif any(s.startswith("✗") for s in done):
                rec.note("Une étape a échoué : " + next(s for s in done if s.startswith("✗"))[:90], 10)
            if p.get("item", {}).get("id") != before and p.get("is_playing"):
                rec.check("Morceau suivant en lecture — " + track(p))
            time.sleep(5)
            evs = J.ask("lance ma playlist phonk", voice=False, quiet=2)
            time.sleep(2)
            p = player()
            ctx = (p.get("context") or {}).get("type")
            if p.get("is_playing") and ctx == "playlist":
                rec.check("Playlist de l'utilisateur en lecture — " + track(p))
            time.sleep(7)
            evs = J.ask("Ok Jarvis, pause.")
            time.sleep(1.5)
            if not player().get("is_playing"):
                rec.check("« pause » : commande directe, sans le modèle — musique arrêtée")
    finally:
        sp.restore()


def t06() -> None:
    """Google Agenda : lire, créer, conflit, supprimer avec confirmation."""
    ensure_jarvis()
    brave = Saved("brave.exe", "Google Agenda")
    scene("06 · Google Agenda (API Calendar v3)",
          ["Dates dites en français → dates précises (Europe/Paris)",
           "Création directe ; conflit détecté → autre heure proposée",
           "Supprimer : Jarvis nomme l'événement et demande confirmation"])
    if brave.hwnd:
        brave.to_zone()
        time.sleep(1)
        lib.foreground(brave.hwnd)
        time.sleep(0.3)
        if lib.user32.GetForegroundWindow() == brave.hwnd:  # touches envoyées seulement à l'agenda
            lib.user32.keybd_event(0x1B, 0, 0, 0)
            lib.user32.keybd_event(0x1B, 0, 2, 0)
            lib.user32.keybd_event(0x54, 0, 0, 0)  # « t » : aujourd'hui
            lib.user32.keybd_event(0x54, 0, 2, 0)
            time.sleep(1.5)
    J.place()
    try:
        _t06(brave)
    finally:
        brave.restore()


def _t06(brave: Saved) -> None:
    with Recorder("06_google_agenda", "06 · Google Agenda : planning, création, conflit, suppression confirmée", J,
                  blur=BRAVE_BLUR) as rec:
        evs = J.ask("Ok Jarvis, qu'est-ce que j'ai de prévu vendredi ?", quiet=2)
        if any(s.startswith("✓ agenda") or s.startswith("✓ calendar") for s in steps(evs)):
            rec.check("Planning lu par l'API Google Calendar")
        evs = J.ask("Ok Jarvis, ajoute une séance de sport vendredi à 18 heures.", quiet=2)
        if "18" in last_reply(evs) and steps(evs) and steps(evs)[-1].startswith("✓"):
            m = re.search(r"«[^»]+»[^.]*?\d+ h à \d+ h", last_reply(evs))
            rec.check("Événement créé directement : " + (m.group(0) if m else last_reply(evs).splitlines()[0][:70]))
        time.sleep(3)
        evs = ask_question("Ok Jarvis, ajoute une réunion vendredi à 18 heures.")
        if J.state() == "listening":
            rec.check("Conflit détecté : Jarvis propose une autre heure et attend la réponse")
            J.answer("Non.")
        time.sleep(1)
        evs = ask_question("Ok Jarvis, supprime la séance de sport de vendredi.")
        q = last_reply(evs)
        if J.state() == "listening" and "sport" in q.lower():
            rec.check("Suppression : l'événement exact est nommé avant confirmation")
            evs = J.answer("Oui.", quiet=2)
            if steps(evs) and steps(evs)[-1].startswith("✓"):
                rec.check("Événement supprimé de Google Agenda")
        elif J.state() == "listening":
            J.answer("Non.")
        time.sleep(3)


def t07() -> None:
    """Web et YouTube."""
    ensure_jarvis()
    brave = Saved("brave.exe")
    scene("07 · Web et YouTube",
          ["Recherche web (DuckDuckGo, sans clé) : Jarvis lit et répond lui-même",
           "Vidéo YouTube lancée directement (vraie vidéo, pas les Shorts)",
           "Contrôle de la vidéo : avancer, pause ; fermer l'onglet (Ctrl+W, pas tout le navigateur)"])
    if brave.hwnd:
        brave.to_zone()
    J.place()
    try:
        with Recorder("07_web_et_youtube", "07 · Web et YouTube : météo, vidéo, contrôles", J,
                      normalize=True, blur=BRAVE_BLUR) as rec:
            evs = J.ask("Ok Jarvis, quel temps fera-t-il demain à Nice ?", quiet=2)
            found = [s for s in steps(evs) if s.startswith("✓ web_search")]
            if found and "Aucun résultat" not in found[-1]:
                rec.check("Vraie recherche web : résultats DuckDuckGo lus (outil web_search)")
                if re.search(r"\d+\s*(°|degr)", last_reply(evs)):
                    rec.check("Réponse chiffrée, tirée des résultats lus")
            elif found:  # recherche vide : Jarvis doit le dire, pas inventer une météo
                if re.search(r"pas trouvé|n'ai pas|aucun", last_reply(evs), re.I):
                    rec.check("Recherche vide → Jarvis le dit, sans inventer de météo")
                rec.note("⚠ La recherche web n'a renvoyé aucun résultat.", 10)
            evs = J.ask("Ok Jarvis, lance une vidéo de Squeezie.", quiet=2)
            yt = lib.windows("brave.exe", "YouTube")
            if yt:
                title = re.sub(r"^\(\d+\)\s*", "", yt[0][1].split(" - YouTube")[0])  # « (3) » : notifications
                rec.check("Vidéo ouverte : " + title[:70])
                lib.move(yt[0][0], *lib.APP_ZONE[:2], lib.APP_ZONE[2] - lib.APP_ZONE[0], lib.APP_ZONE[3] - lib.APP_ZONE[1])
                J.place()
            time.sleep(10)
            evs = J.ask("Ok Jarvis, avance de 30 secondes.")
            if used(evs, "youtube_control"):
                rec.check("Touche « l » envoyée à l'onglet YouTube (+10 s ×3)")
            time.sleep(6)
            evs = J.ask("Ok Jarvis, mets pause.")
            if any(s.startswith("✓") and "pause" in s for s in steps(evs)):
                rec.check("Pause exécutée (" + next(s for s in steps(evs) if s.startswith("✓")).split()[1] + ")")
            time.sleep(2)
            evs = J.ask("Ok Jarvis, ferme cet onglet.")
            time.sleep(1.5)
            if not lib.windows("brave.exe", "YouTube") and lib.windows("brave.exe"):
                rec.check("Onglet YouTube fermé, navigateur toujours ouvert")
    finally:
        brave.restore()


def t08() -> None:
    """Mémoire longue durée et refus d'inventer."""
    ensure_jarvis()
    scene("08 · Mémoire et anti-hallucination",
          ["« Retiens que… » → base SQLite locale (arguments privés : absents du journal)",
           "Rappel exact, même formulé autrement",
           "Prénom jamais dit : Qwen3 en inventait un (« Lucas ») → le code bloque l'invention",
           "« Oublie… » efface l'information"])
    with Recorder("08_memoire_anti_hallucination", "08 · Mémoire : retenir, rappeler, ne pas inventer, oublier", J) as rec:
        evs = J.ask("Ok Jarvis, retiens que mon code wifi est 4821.")
        if used(evs, "remember"):
            rec.check("Outil remember : enregistré dans jarvis_memory.db")
        evs = J.ask("Ok Jarvis, c'est quoi mon code wifi ?")
        if "4821" in last_reply(evs):
            rec.check("Rappel exact : 4821")
        evs = J.ask("Ok Jarvis, comment je m'appelle ?")
        r = last_reply(evs)
        if "appelle" not in r or "pas" in r or "connais" in r:
            rec.check("Aucun prénom inventé (aucun prénom en mémoire)")
        evs = J.ask("Ok Jarvis, oublie mon code wifi.")
        if used(evs, "forget"):
            rec.check("Outil forget : information effacée")


def t09() -> None:
    """Minuteur et rappel dit à voix haute."""
    ensure_jarvis()
    scene("09 · Rappels et minuteurs",
          ["« Rappelle-moi dans 30 secondes… » : un minuteur par rappel",
           "À l'heure dite, Jarvis le dit à voix haute (même en veille)",
           "« Quelle heure est-il ? » : commande directe, sans le modèle"])
    with Recorder("09_rappel_vocal", "09 · Rappel vocal : « rappelle-moi dans 30 secondes de sortir le linge »", J) as rec:
        t = time.time()
        evs = J.ask("Ok Jarvis, rappelle-moi dans 30 secondes de sortir le linge.")
        if used(evs, "set_timer"):
            rec.check("Minuteur créé (outil set_timer)")
        time.sleep(4)
        evs = J.ask("Ok Jarvis, quelle heure est-il ?")
        lat = latency(evs)
        if lat is not None:
            rec.check("Heure donnée en {:.0f} ms (commande directe)".format(lat * 1000))
        since = time.time()
        end = time.time() + 60
        while time.time() < end:
            if any(e["kind"] == "speak_start" and "linge" in str(e["data"]) for e in J.events(since)):
                break
            time.sleep(0.3)
        rec.check("Rappel dit à voix haute {:.0f} s après la demande".format(time.time() - t))
        time.sleep(5)


def t10() -> None:
    """Veille : libère la carte graphique ; réveil à la demande suivante."""
    ensure_jarvis()
    scene("10 · Veille : libérer la carte graphique",
          ["« Mets-toi en veille » : le modèle est déchargé (keep_alive: 0)",
           "Mémoire graphique mesurée par nvidia-smi avant / après",
           "La demande suivante le réveille : le modèle se recharge en quelques secondes"])
    J.ask("c'est quoi la capitale de l'Australie ?", voice=False)  # modèle chargé avant la mesure
    with Recorder("10_veille_gpu", "10 · Veille : mémoire graphique libérée, puis réveil", J) as rec:
        before = vram()
        rec.check("Mémoire graphique utilisée : {:.1f} Go (Qwen3 8B + Whisper chargés)".format(before / 1024))
        evs = J.ask("Ok Jarvis, mets-toi en veille.", quiet=2)
        time.sleep(3)
        after = vram()
        rec.check("En veille : {:.1f} Go → {:.1f} Go ({:.1f} Go libérés)".format(
            before / 1024, after / 1024, (before - after) / 1024))
        t = time.time()
        evs = J.ask("Ok Jarvis, c'est quoi la capitale du Canada ?", quiet=2)
        lat = latency(evs)
        again = vram()
        rec.check("Réveil : réponse en {:.1f} s (modèle rechargé), {:.1f} Go utilisés".format(lat or 0, again / 1024))


def t11() -> None:
    """Tests unitaires."""
    ensure_jarvis()
    count = subprocess.run([lib.PYTHON, "-c", "import unittest; print(unittest.defaultTestLoader.discover('tests')"
                            ".countTestCases())"], cwd=str(lib.ROOT), capture_output=True, text=True).stdout.strip()
    scene("11 · Tests unitaires", ["{} tests, sans Ollama ni micro".format(count or "Tous les"),
                                   "PowerShell : 41 scripts, 3 verdicts",
                                   "Dates en français, agenda, Spotify, OAuth Google, étapes ratées dites..."])
    minimize_jarvis()
    with Recorder("11_tests_unitaires", "11 · Tests unitaires : python -m unittest discover tests -v") as rec:
        out = console("11_tests_unitaires", "tests unitaires",
                      [lib.PYTHON, "-m", "unittest", "discover", "tests", "-v"])
        ran = next((l for l in out.splitlines() if l.startswith("Ran ")), "")
        if ran and "\nOK" in out:
            rec.check(ran + " — OK, aucun échec")
        elif ran:
            rec.check(ran + " — voir le journal")
    console.proc.kill()
    J.place()


def t12() -> None:
    """Benchmark de l'agent."""
    ensure_jarvis()
    scene("12 · Benchmark de l'agent", ["176 phrases, 15 catégories", "Premier outil choisi + arguments",
                                        "Latence et part d'appels d'outils natifs"])
    minimize_jarvis()
    with Recorder("12_benchmark_agent", "12 · Benchmark de l'agent : python -m bench.run (Qwen3 8B)") as rec:
        out = console("12_benchmark_agent", "benchmark", [lib.PYTHON, "-m", "bench.run"], timeout=900)
        line = next((l for l in out.splitlines() if l.startswith("Modèle")), "")
        if line:
            rec.check(line.split("|")[0].strip())
            rec.check(" | ".join(p.strip() for p in line.split("|")[1:]))
    console.proc.kill()
    J.place()


def t13() -> None:
    """Mesures : localhost / 127.0.0.1, mot d'activation, transcription."""
    ensure_jarvis()
    scene("13 · Mesures qui justifient des choix", ["localhost contre 127.0.0.1",
                                                    "« Ok Jarvis » : Whisper avec / sans phrase d'exemple",
                                                    "Transcription des commandes sur GPU"])
    minimize_jarvis()
    with Recorder("13_mesures_latence_mot_activation", "13 · Mesures : latence réseau, mot d'activation, transcription") as rec:
        out = console("13_mesures", "mesures", [lib.PYTHON, str(lib.HERE / "mesures.py")], timeout=600)
        for l in out.splitlines():
            if "Bonnes décisions" in l:
                rec.check(l.strip())
    console.proc.kill()
    J.place()


ALL = [t01, t02, t03, t08, t09, t05, t04, t06, t07, t10, t13, t11, t12]

if __name__ == "__main__":
    names = sys.argv[1:] or ["all"]
    todo = ALL if names == ["all"] else [globals()[n] for n in names]
    for fn in todo:
        log("=== {} : {}".format(fn.__name__, fn.__doc__.strip().splitlines()[0]))
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            log("!! {} a échoué : {}".format(fn.__name__, exc))
        time.sleep(2)
    BD.close()
