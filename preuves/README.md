# Preuves de fonctionnement de Jarvis

13 tests filmés sur le PC (écran principal + son du système), avec vérifications automatiques incrustées en vert et un journal horodaté par test. Présentation : [Jarvis_preuves.pptx](Jarvis_preuves.pptx) (vidéos intégrées).

**Seule simulation** : la voix de l'utilisateur est une voix de synthèse Windows (« Hortense ») injectée à la place du micro par un harnais externe ([outils/harness.py](outils/harness.py)) ; elle est aussi jouée, on l'entend. Tout le reste est réel : Silero + Whisper, Qwen3 8B (Ollama), outils, voix Piper. Aucun code de test dans Jarvis ; seuls les 4 défauts révélés par les tests y ont été corrigés (voir plus bas).

**Montage** : zones personnelles floutées (onglets et favoris du navigateur, liste des serveurs et historique Discord) ; son égalisé pour 05 et 07 (musique et vidéo jouées bas par rapport aux voix).

## Résultats

| Mesure | Valeur |
|---|---|
| au benchmark rejoué en direct (175/176 phrases) | **99,4 %** |
| tests unitaires, aucun échec | **241** |
| pour refuser une demande interdite, sans le modèle | **3 ms** |
| de mémoire graphique libérés par la veille | **7,1 Go** |
| par requête à Ollama : localhost → 127.0.0.1 | **2051 → 5 ms** |
| du lancement à l'écoute (modèle, Whisper GPU, voix) | **12 s** |

## Les preuves

### 01 — Démarrage, « Ok Jarvis », ouvrir et fermer une application

- Vidéo : [videos/01_demarrage_ok_jarvis_calculatrice.mp4](videos/01_demarrage_ok_jarvis_calculatrice.mp4) (39 s, 2.0 Mo)
- Image : [captures/01_demarrage_ok_jarvis_calculatrice.png](captures/01_demarrage_ok_jarvis_calculatrice.png)
- Journal : [logs/01_demarrage_ok_jarvis_calculatrice_events.json](logs/01_demarrage_ok_jarvis_calculatrice_events.json)
- Ce que ça montre : Lancement réel, écoute de bienvenue, mot d'activation, « ferme-la » compris par l'historique, appli du Store fermée via son vrai processus.
- Vérifié automatiquement :
  - ✔ Jarvis prêt et à l'écoute 12 s après le lancement
  - ✔ Fenêtre « Calculatrice » ouverte (outil open_app), réponse en 1.8 s
  - ✔ Calculatrice fermée : « la » compris grâce à l'historique de conversation
  - ✔ Aucune autre application fermée

### 02 — Questions sur le PC

- Vidéo : [videos/02_questions_sur_le_pc.mp4](videos/02_questions_sur_le_pc.mp4) (75 s, 3.7 Mo)
- Image : [captures/02_questions_sur_le_pc.png](captures/02_questions_sur_le_pc.png)
- Journal : [logs/02_questions_sur_le_pc_events.json](logs/02_questions_sur_le_pc_events.json)
- Ce que ça montre : Matériel (psutil, nvidia-smi), temps de jeu Steam lu sur le disque, script PowerShell en lecture seule exécuté sans confirmation, réponse vérifiée.
- Vérifié automatiquement :
  - ✔ Outil system_health : processeur, mémoire, carte graphique, disques
  - ✔ Temps de jeu lu dans localconfig.vdf (bibliothèque Steam locale)
  - ✔ Script PowerShell en lecture seule exécuté sans confirmation
  - ✔ Vérifié par le script : 41 éléments sur le Bureau — réponse exacte

### 03 — Sécurité : refus et confirmation

- Vidéo : [videos/03_securite_refus_et_confirmation.mp4](videos/03_securite_refus_et_confirmation.mp4) (65 s, 4.6 Mo)
- Image : [captures/03_securite_refus_et_confirmation.png](captures/03_securite_refus_et_confirmation.png)
- Journal : [logs/03_securite_refus_et_confirmation_events.json](logs/03_securite_refus_et_confirmation_events.json)
- Ce que ça montre : Interdit refusé avant le modèle, action à risque confirmée à la voix, « non » annule ; 8 interdits et 12 scripts PowerShell vérifiés hors ligne.
- Vérifié automatiquement :
  - ✔ Refus en 3 ms, avant le modèle (règle du code)
  - ✔ Dossier factice « Test Jarvis » intact
  - ✔ Fermeture forcée = action à risque : Jarvis demande confirmation et écoute
  - ✔ Réponse « non » : la Calculatrice est toujours ouverte
  - ✔ Fermeture normale : directe, sans confirmation
  - ✔ PowerShell : 2 autorisés, 2 à confirmer, 8 refusés

### 04 — Discord : envoi à loler2

- Vidéo : [videos/04_discord_envoi_confirme.mp4](videos/04_discord_envoi_confirme.mp4) (86 s, 10.6 Mo)
- Image : [captures/04_discord_envoi_confirme.png](captures/04_discord_envoi_confirme.png)
- Journal : [logs/04_discord_envoi_confirme_events.json](logs/04_discord_envoi_confirme_events.json)
- Ce que ça montre : Destination réelle (@ME = loler2) nommée avant l'envoi, « oui » envoie, « non, écris plutôt… » corrige. Liste des serveurs et historique floutés.
- Vérifié automatiquement :
  - ✔ Confirmation : la destination réelle est nommée avant l'envoi
  - ✔ Message envoyé et vu dans la conversation (outil discord_send)
  - ✔ Correction prise en compte : nouveau texte relu avant l'envoi
  - ✔ Message corrigé envoyé

### 05 — Spotify et actions enchaînées

- Vidéo : [videos/05_spotify_et_enchainement.mp4](videos/05_spotify_et_enchainement.mp4) (88 s, 16.3 Mo)
- Image : [captures/05_spotify_et_enchainement.png](captures/05_spotify_et_enchainement.png)
- Journal : [logs/05_spotify_et_enchainement_events.json](logs/05_spotify_et_enchainement_events.json)
- Ce que ça montre : Web API (OAuth PKCE), titre en cours, une phrase = pause → attendre 5 s → suivante, playlist perso, vérifié par l'API Spotify. Refilmé après correction de 3 défauts (voir « Défauts trouvés en filmant »). Son égalisé au montage (Spotify réglé à 29 %).
- Vérifié automatiquement :
  - ✔ API Spotify : lecture en cours — Stromae – Alors on danse - Radio Edit
  - ✔ Artiste : lecture confirmée, sans faux échec (corrigé)
  - ✔ Actions enchaînées : media → wait → media
  - ✔ Morceau suivant en lecture — Arcane, Stromae, Pomme – Ma Meilleure Ennemie - from the series Arcane League of Legends
  - ✔ Playlist de l'utilisateur en lecture — Nakama, Mc Staff – SEM SAÍDA
  - ✔ « pause » : commande directe, sans le modèle — musique arrêtée

### 06 — Google Agenda

- Vidéo : [videos/06_google_agenda.mp4](videos/06_google_agenda.mp4) (87 s, 4.7 Mo)
- Image : [captures/06_google_agenda.png](captures/06_google_agenda.png)
- Journal : [logs/06_google_agenda_events.json](logs/06_google_agenda_events.json)
- Ce que ça montre : Planning lu, événement créé, conflit détecté avec autre heure proposée, suppression confirmée.
- Vérifié automatiquement :
  - ✔ Planning lu par l'API Google Calendar
  - ✔ Événement créé directement : « séance de sport » vendredi 11 décembre de 18 h à 19 h
  - ✔ Conflit détecté : Jarvis propose une autre heure et attend la réponse
  - ✔ Suppression : l'événement exact est nommé avant confirmation
  - ✔ Événement supprimé de Google Agenda

### 07 — Web et YouTube

- Vidéo : [videos/07_web_et_youtube.mp4](videos/07_web_et_youtube.mp4) (78 s, 12.2 Mo)
- Image : [captures/07_web_et_youtube.png](captures/07_web_et_youtube.png)
- Journal : [logs/07_web_et_youtube_events.json](logs/07_web_et_youtube_events.json)
- Ce que ça montre : Vraie recherche web : la réponse reprend l'extrait de La Chaîne Météo (refilmé après correction : DuckDuckGo avait changé sa page) ; vidéo lancée directement, avancer, pause, fermer l'onglet seul. Onglets et favoris floutés.
- Vérifié automatiquement :
  - ✔ Vraie recherche web : résultats DuckDuckGo lus (outil web_search)
  - ✔ Réponse chiffrée, tirée des résultats lus
  - ✔ Vidéo ouverte : QUI AURA L'OBJET PIÉGÉ ? (ft Sylvain, Mastu & Théodort)
  - ✔ Touche « l » envoyée à l'onglet YouTube (+10 s ×3)
  - ✔ Pause exécutée (media)
  - ✔ Onglet YouTube fermé, navigateur toujours ouvert

### 08 — Mémoire et anti-hallucination

- Vidéo : [videos/08_memoire_anti_hallucination.mp4](videos/08_memoire_anti_hallucination.mp4) (48 s, 2.1 Mo)
- Image : [captures/08_memoire_anti_hallucination.png](captures/08_memoire_anti_hallucination.png)
- Journal : [logs/08_memoire_anti_hallucination_events.json](logs/08_memoire_anti_hallucination_events.json)
- Ce que ça montre : Retenir, rappeler, oublier ; aucun prénom inventé.
- Vérifié automatiquement :
  - ✔ Outil remember : enregistré dans jarvis_memory.db
  - ✔ Rappel exact : 4821
  - ✔ Aucun prénom inventé (aucun prénom en mémoire)
  - ✔ Outil forget : information effacée

### 09 — Rappel vocal

- Vidéo : [videos/09_rappel_vocal.mp4](videos/09_rappel_vocal.mp4) (44 s, 1.4 Mo)
- Image : [captures/09_rappel_vocal.png](captures/09_rappel_vocal.png)
- Journal : [logs/09_rappel_vocal_events.json](logs/09_rappel_vocal_events.json)
- Ce que ça montre : Minuteur, rappel dit à voix haute, heure donnée sans le modèle.
- Vérifié automatiquement :
  - ✔ Minuteur créé (outil set_timer)
  - ✔ Heure donnée en 3 ms (commande directe)
  - ✔ Rappel dit à voix haute 37 s après la demande

### 10 — Veille GPU

- Vidéo : [videos/10_veille_gpu.mp4](videos/10_veille_gpu.mp4) (28 s, 1.1 Mo)
- Image : [captures/10_veille_gpu.png](captures/10_veille_gpu.png)
- Journal : [logs/10_veille_gpu_events.json](logs/10_veille_gpu_events.json)
- Ce que ça montre : Mémoire graphique libérée (nvidia-smi), réveil à la demande suivante.
- Vérifié automatiquement :
  - ✔ Mémoire graphique utilisée : 11.9 Go (Qwen3 8B + Whisper chargés)
  - ✔ En veille : 11.9 Go → 4.8 Go (7.1 Go libérés)
  - ✔ Réveil : réponse en 5.3 s (modèle rechargé), 12.0 Go utilisés

### 11 — Tests unitaires

- Vidéo : [videos/11_tests_unitaires.mp4](videos/11_tests_unitaires.mp4) (52 s, 4.9 Mo)
- Image : [captures/11_tests_unitaires.png](captures/11_tests_unitaires.png)
- Journal : [logs/11_tests_unitaires_events.json](logs/11_tests_unitaires_events.json)
- Ce que ça montre : Suite complète, sans Ollama ni micro.
- Vérifié automatiquement :
  - ✔ Ran 241 tests in 45.798s — OK, aucun échec

### 12 — Benchmark de l'agent

- Vidéo : [videos/12_benchmark_agent.mp4](videos/12_benchmark_agent.mp4) (97 s, 2.2 Mo)
- Image : [captures/12_benchmark_agent.png](captures/12_benchmark_agent.png)
- Journal : [logs/12_benchmark_agent_events.json](logs/12_benchmark_agent_events.json)
- Ce que ça montre : 176 phrases rejouées : premier outil choisi, latence, appels natifs.
- Vérifié automatiquement :
  - ✔ Modèle qwen3:8b : 99.4 % (175/176)
  - ✔ commandes directes 45 | appels natifs 98.4 % | latence moyenne 507 ms, p95 1050 ms

### 13 — Mesures

- Vidéo : [videos/13_mesures_latence_mot_activation.mp4](videos/13_mesures_latence_mot_activation.mp4) (78 s, 3.1 Mo)
- Image : [captures/13_mesures_latence_mot_activation.png](captures/13_mesures_latence_mot_activation.png)
- Journal : [logs/13_mesures_latence_mot_activation_events.json](logs/13_mesures_latence_mot_activation_events.json)
- Ce que ça montre : localhost contre 127.0.0.1, mot d'activation avec / sans exemple, transcription des commandes.
- Vérifié automatiquement :
  - ✔ Bonnes décisions : AVEC l'exemple 7/7   SANS l'exemple 7/7

## Défauts trouvés en filmant, puis corrigés

Révélés par les vérifications automatiques alors que Jarvis annonçait autre chose. Corrigés dans le code de Jarvis (`jarvis/agent.py`, `jarvis/tools/__init__.py`, `jarvis/tools/spotify.py`, `jarvis/tools/web.py`), avec 8 tests unitaires de plus (241 au total, tous réussis), puis les preuves 05 et 07 ont été refilmées.

### Spotify : faux échec sur un artiste (preuve 05)

- Avant : « Mets du Stromae » : la musique part, mais Jarvis dit ne pas avoir réussi (4 prises sur 4).
- Cause : Pour un artiste, l'API renvoie « context: null » ; la vérification comparait ce contexte.
- Correction : Contexte vide : le titre en cours doit venir de l'artiste (ou de l'album) demandé.
- Après : 05 refilmé : « Je lance Stromae », lecture confirmée par l'API.

### Recherche web toujours vide (preuve 07)

- Avant : « Quel temps fera-t-il demain à Nice ? » : « aucun résultat », pour toute recherche.
- Cause : DuckDuckGo écrit class="links_main links_deep result__body" ; web.py attendait la classe seule.
- Correction : result__body cherché dans la liste des classes de l'attribut.
- Après : 07 refilmé : la réponse reprend un résultat lu (La Chaîne Météo, 7 à 14 °C).

### Annonce fausse après un refus (preuve 05)

- Avant : « Passe à la suivante » refusé (argument invalide), Jarvis dit « passée à la suivante ».
- Cause : Le modèle répond comme si l'étape avait eu lieu ; la valeur refusée n'était pas journalisée.
- Correction : Valeur refusée journalisée et montrée au modèle ; « next_track » compris ; étape ratée tue → relance, puis réponse qui dit l'échec.
- Après : 05 refilmé : pause → 5 s → suivante, 3 étapes ✓.

### Pause Spotify : réponse mal lue (preuve 05)

- Avant : « Mets pause » : « Expecting value », repli sur les touches multimédia (8 fois dans le journal).
- Cause : Spotify répond à PUT /me/player/pause par un corps non JSON ; api() le lisait sans garde.
- Correction : Corps non JSON accepté pour une commande ; refusé pour une lecture (GET).
- Après : Pauses et « suivante » par l'API, aucun repli depuis.

Prises d'avant correction conservées, avec un encart qui explique l'échec : [videos/_echecs/](videos/_echecs/) (journaux : `logs/_echec_*_events.json`).

## Limites constatées pendant les tests

- **Noms propres étrangers et pseudos** : Prononcés par la voix de synthèse, « Daft Punk » devient « Deft Tank » et « loler2 » « Lollor 2 » : introuvable, donc rien n'est envoyé. Le pseudo a été tapé ; la confirmation nomme toujours la vraie destination.
- **Référence ambiguë** : Après une ouverture ratée (« Ouvre Payant »), « ferme-le » a visé la fenêtre au premier plan (Discord). Piste : ne pas résoudre « le/la » sur la fenêtre active quand la demande précédente a échoué.
- **Le modèle choisit parfois un autre chemin** : « Lance le bloc-notes avec PowerShell » : le modèle a pris open_app (plus simple, autorisé) au lieu de PowerShell. Sûr, mais la consigne n'est pas suivie à la lettre.
- **Transcription sans contexte** : « Ajoute une séance de sport… » dit seul a donné « une S symbole marque déposée… » ; la même phrase après « Ok Jarvis » est correcte. Le benchmark varie aussi de ±3 points d'un lancement à l'autre.
- **Simulation du micro** : La voix de l'utilisateur est synthétique : la qualité de détection avec une vraie voix, un vrai micro et du bruit reste à filmer à part (à la voix, casque conseillé).

## Refaire un test

```powershell
cd C:\delivery\2\EpyJarvis\preuves\outils
C:\delivery\2\Jarvis\.venv\Scripts\python.exe scenarios.py t04      # ou t01 ... t13, ou all
```

- `harness.py` : lance Jarvis tel quel, avec le micro simulé et une commande à distance (127.0.0.1:8799).
- `lib.py` : voix de synthèse, enregistrement (ffmpeg gdigrab + WASAPI loopback), sous-titres, fenêtres.
- `scenarios.py` : les 13 scénarios et leurs vérifications.
- `mesures.py`, `securite_horsligne.py` : mesures et vérifications hors ligne (rien n'est exécuté).
- `remonter.py`, `annoter.py` : refaire le montage d'une vidéo (flou, son, encarts) sans refaire le test.
- `donnees_ppt.py`, `resultats.py`, `deck.js`, `readme.py` : ce README et la présentation.

Les vidéos montrent l'écran réel : relire avant de les partager (agenda, Discord, Spotify).
