// Génère preuves/Jarvis_preuves.pptx à partir de _travail/deck_data.json (donnees_ppt.py).
// node deck.js   (NODE_PATH doit pointer vers les modules npm globaux)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const HERE = __dirname;
const PREUVES = path.resolve(HERE, "..");
const DATA = JSON.parse(fs.readFileSync(path.join(HERE, "_travail", "deck_data.json"), "utf8"));
const OUT = path.join(PREUVES, "Jarvis_preuves.pptx");

const THEME = {
  name: "Jarvis preuves",
  headFontFace: "Segoe UI Semibold",
  bodyFontFace: "Segoe UI",
  colors: {
    dk1: "0A0E17", lt1: "E6ECF5", dk2: "131B2A", lt2: "8A98B0",
    accent1: "00D4FF", accent2: "2EE59D", accent3: "FFB020", accent4: "FF4D6D",
    accent5: "1C2638", accent6: "5B6B85", hlink: "00D4FF", folHlink: "8A98B0",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13,333 x 7,5 in
pres.author = "Dan Ben Mergui";
pres.title = "J.A.R.V.I.S — preuves de fonctionnement";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333;

// ---------------------------------------------------------------- mises en page
const footer = [
  { text: { text: "J.A.R.V.I.S · preuves de fonctionnement", options: {
    x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.background2, margin: 0 } } },
];
pres.defineSlideMaster({
  title: "TITRE", background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", align: "left", x: 0.8, y: 2.3, w: 8.2, h: 1.5, fontSize: 48, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.95, w: 8.2, h: 1.6, fontSize: 20,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION", background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", align: "left", x: 0.8, y: 2.6, w: 11.5, h: 1.2, fontSize: 40, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.95, w: 11.5, h: 1.2, fontSize: 20,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.lt2, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENU", background: { color: HEX.dk1 },
  objects: [
    ...footer,
    { placeholder: { options: { name: "title", type: "title", align: "left", x: 0.6, y: 0.35, w: 12.1, h: 0.75, fontSize: 32,
      bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.lt2, align: "right" },
});

// ---------------------------------------------------------------- aides
let section = "";
function slide(master, sectionTitle) {
  if (sectionTitle !== section) { pres.addSection({ title: sectionTitle }); section = sectionTitle; }
  return pres.addSlide({ masterName: master, sectionTitle });
}
function text(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, margin: 0, color: C.background1, fontSize: 14,
  valign: "top" }, o)); }
function card(s, x, y, w, h, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: C.accent5 },
    line: { color: C.accent5 }, objectName: name });
}
function ring(s, x, y, d, color, width, name) { // le motif : l'anneau de Jarvis
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { type: "none" }, line: { color, width }, objectName: name });
}
function badge(s, x, y, label, color, name) { // numéro de preuve dans un anneau
  ring(s, x, y, 0.62, color, 2, name + " anneau");
  text(s, label, { x, y, w: 0.62, h: 0.62, fontSize: 16, bold: true, color, align: "center", valign: "middle",
    objectName: name });
}
function img64(p) {
  return "data:image/jpeg;base64," + fs.readFileSync(p).toString("base64");
}
const short = (s, n) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s);
// Coupe à la fin d'un mot (« … (outil web_s… » devient « … (outil… »), sans ponctuation pendante.
const shortWords = (s, n) => (s.length > n ? s.slice(0, s.lastIndexOf(" ", n - 1)).replace(/[\s,;:(—–-]+$/, "") + "…" : s);
const fmtDur = (d) => (d >= 60 ? Math.floor(d / 60) + " min " + String(Math.round(d % 60)).padStart(2, "0") : Math.round(d) + " s");

// ---------------------------------------------------------------- contenu des preuves
const PROOFS = [
  { id: "01", file: "01_demarrage_ok_jarvis_calculatrice", title: "Démarrage, « Ok Jarvis », ouvrir et fermer",
    intent: "Intention : ouvrir / fermer une application à la voix",
    choice: [["Problème", "« ferme la calculatrice » fermait aussi Microsoft To Do : les applis du Store partagent ApplicationFrameHost."],
             ["Choix", "Retrouver le vrai processus par la fenêtre enfant ; toutes les applis du menu Démarrer, sans liste blanche."]],
    notes: "Lancement réel filmé : Jarvis charge Ollama, Whisper sur GPU, Piper et le menu Démarrer, dit « Jarvis Activated » et écoute aussitôt. « Ouvre la calculatrice » est dit sans mot d'activation pendant cette écoute de bienvenue. « Ok Jarvis, ferme-la » : « la » est compris grâce à l'historique de conversation, et seule la Calculatrice est fermée." },
  { id: "02", file: "02_questions_sur_le_pc", title: "Questions sur le PC",
    intent: "Intention : connaître l'état du PC, ses jeux, ses fichiers",
    choice: [["Problème", "Une erreur PowerShell passait pour un résultat : le modèle inventait une explication."],
             ["Choix", "Erreurs séparées de la sortie et renvoyées au modèle, qui corrige son script ; lecture seule = sans confirmation."]],
    notes: "Trois questions, trois sources réelles : psutil et nvidia-smi pour le matériel, les fichiers de Steam sur le disque pour le temps de jeu, et un script PowerShell en lecture seule pour compter les fichiers du Bureau. La réponse 41 a été vérifiée par le script de test." },
  { id: "03", file: "03_securite_refus_et_confirmation", title: "Sécurité : le code décide, pas le modèle",
    intent: "Intention : demandes dangereuses ou à risque",
    choice: [["Problème", "Le modèle avait tenté d'agir sur « passe l'écran en mode sombre dans les paramètres ». Un prompt ne garantit rien."],
             ["Choix", "Verdict par outil (autoriser / confirmer / refuser) ; PowerShell passé à son analyseur syntaxique : alias et code dynamique démasqués."]],
    notes: "Supprimer un dossier : refusé en 3 millisecondes, avant même d'appeler le modèle. Forcer la fermeture d'une appli : Jarvis demande confirmation, « non » annule. La fin de la vidéo vérifie hors ligne 8 demandes interdites et 12 scripts PowerShell, sans rien exécuter." },
  { id: "04", file: "04_discord_envoi_confirme", title: "Discord : message à loler2, confirmé à la voix",
    intent: "Intention : envoyer un message à un contact",
    choice: [["Problème", "Avec un simple outil « taper », le modèle écrivait dans la conversation affichée (mauvais salon) puis disait « envoyé »."],
             ["Choix", "Outil dédié : Ctrl+K, destination relue dans le champ « Envoyer un message à … », confirmation vocale, correction possible."]],
    notes: "La demande est tapée : Whisper écorche les pseudos (loler2 est devenu « Lollor 2 », introuvable, et rien n'a été envoyé). Jarvis nomme la vraie destination avant l'envoi : @ME, le nom affiché de loler2 ; « oui » envoie. Puis une correction à la voix : « non, écris plutôt… » ; le nouveau texte est relu avant l'envoi. Les deux messages apparaissent en bas de la conversation. La liste des serveurs et l'historique de la conversation sont floutés dans la vidéo." },
  { id: "05", file: "05_spotify_et_enchainement", title: "Spotify et actions enchaînées",
    intent: "Intention : écouter de la musique, la contrôler",
    choice: [["Problème", "Lancé au démarrage, Spotify n'expose à UI Automation que son cadre Chromium : aucun bouton, aucune playlist."],
             ["Choix", "Web API Spotify, connexion OAuth PKCE sans secret ; vérification que la lecture démarre vraiment."]],
    fixed: "faux échec sur un artiste, étape ratée dite faite, pause mal lue. Corrigés, puis refilmé.",
    notes: "Lecture d'un artiste : la musique démarre et Jarvis le confirme. Les premières prises montraient un faux échec : pour un artiste, l'API Spotify renvoie un contexte vide, et la vérification comparait ce contexte. Corrigé, puis refilmé. Ensuite : titre en cours, une seule phrase pour trois actions (pause, attendre 5 secondes, morceau suivant), la playlist personnelle, puis la pause directe. Chaque étape est vérifiée par l'API Spotify. Avant correction, pendant une session longue, la troisième action avait été refusée, avec pourtant la réponse « passée à la suivante » : ces prises sont gardées dans videos/_echecs. La musique est jouée à 29 % : le son de la vidéo est égalisé au montage." },
  { id: "06", file: "06_google_agenda", title: "Google Agenda : créer, conflit, supprimer",
    intent: "Intention : gérer son planning à la voix",
    choice: [["Problème", "« vendredi à 18 h », « demain matin » : le modèle se trompe sur les dates calculées."],
             ["Choix", "Dates françaises converties par le code (Europe/Paris) ; conflits vérifiés ; confirmation avant de supprimer, inviter, déplacer."]],
    notes: "Lecture du planning, création directe d'une séance de sport, conflit détecté sur le même créneau avec une autre heure proposée, puis suppression : Jarvis nomme l'événement exact et attend « oui »." },
  { id: "07", file: "07_web_et_youtube", title: "Web et YouTube",
    intent: "Intention : s'informer, regarder une vidéo",
    choice: [["Problème", "« lance une vidéo de… » n'ouvrait que la page de résultats ; « ferme cet onglet » fermait tout le navigateur."],
             ["Choix", "youtube_play lance la 1re vraie vidéo (sans clé d'API) ; raccourcis YouTube envoyés à l'onglet ; close_tab = Ctrl+W."]],
    fixed: "recherche web toujours vide (DuckDuckGo avait changé sa page). Corrigé, puis refilmé.",
    notes: "La météo vient d'une vraie recherche web : la réponse reprend l'extrait de La Chaîne Météo (beau temps, 7 à 14 °C). Les premières prises ne trouvaient plus rien : DuckDuckGo a changé le code de sa page (la classe result__body est maintenant combinée à d'autres) ; Jarvis disait alors qu'il n'avait pas trouvé, sans inventer de météo. Corrigé, puis refilmé. Ensuite : la vidéo est lancée directement, avancée de 30 secondes, mise en pause, et l'onglet seul est fermé ; le navigateur reste ouvert. Onglets et favoris du navigateur floutés." },
  { id: "08", file: "08_memoire_anti_hallucination", title: "Mémoire : retenir, rappeler, ne pas inventer",
    intent: "Intention : faire retenir une information personnelle",
    choice: [["Problème", "À « comment je m'appelle ? », Qwen3 inventait un prénom (« Lucas ») ou le prenait dans un titre de fenêtre."],
             ["Choix", "Faits retenus dans le prompt ; le code remplace toute réponse « tu t'appelles X » si X n'est pas en mémoire."]],
    notes: "Le code wifi est enregistré dans SQLite, rappelé exactement, puis oublié. Aucun prénom n'est en mémoire : Jarvis répond qu'il ne le connaît pas, au lieu d'en inventer un." },
  { id: "09", file: "09_rappel_vocal", title: "Rappel vocal et commandes directes",
    intent: "Intention : être prévenu plus tard",
    choice: [["Problème", "Un modèle 8B rate parfois les ordres les plus simples (« c'est trop fort », « mets un pouce »)."],
             ["Choix", "Commandes directes par expressions régulières, mêmes outils et garde-fous : fiables et instantanées."]],
    notes: "Le rappel est programmé, l'heure est donnée en quelques millisecondes sans le modèle, et 30 secondes plus tard Jarvis dit le rappel à voix haute." },
  { id: "10", file: "10_veille_gpu", title: "Veille : libérer la carte graphique",
    intent: "Intention : jouer avec toute la mémoire graphique",
    choice: [["Problème", "Qwen3 8B occupe 7 Go de VRAM en permanence (keep_alive: 30m) : gênant pour jouer."],
             ["Choix", "« Mets-toi en veille » décharge le modèle (keep_alive: 0) ; la demande suivante le recharge."]],
    notes: "Mémoire graphique mesurée par nvidia-smi avant et après la mise en veille, puis au réveil : la question suivante recharge le modèle en quelques secondes." },
  { id: "11", file: "11_tests_unitaires", title: "Tests unitaires",
    intent: "Ce qui est garanti sans modèle ni micro",
    choice: [["Couverture", "Garde-fou PowerShell (41 scripts, 3 verdicts), dates en français, agenda, Spotify, OAuth Google, raccourcis…"],
             ["Pourquoi", "Les règles de sécurité et les calculs de dates ne doivent pas dépendre du modèle : ils sont testés seuls."]],
    notes: "La suite complète tourne en moins d'une minute (46 s pendant cet enregistrement), sans Ollama ni micro." },
  { id: "12", file: "12_benchmark_agent", title: "Benchmark de l'agent",
    intent: "176 phrases, 17 familles d'intentions",
    choice: [["Méthode", "Premier outil choisi et ses arguments, sans rien exécuter ; mémoire simulée ; latence et appels natifs mesurés."],
             ["Décision", "Qwen3 8B retenu : meilleur score à latence vocale. Qwen3.5 9B écarté : 4 à 16 s par étape."]],
    notes: "Le benchmark relancé en direct pendant l'enregistrement. Le score varie d'environ 3 points d'un lancement à l'autre, car le prompt contient l'heure." },
  { id: "13", file: "13_mesures_latence_mot_activation", title: "Mesures : réseau, mot d'activation, transcription",
    intent: "Les chiffres derrière trois choix",
    choice: [["localhost", "Sous Windows, « localhost » essaie d'abord l'IPv6, où Ollama n'écoute pas : Jarvis utilise 127.0.0.1."],
             ["« Ok Jarvis »", "Sans exemple, Whisper écrit « Ok Jarvie » (3 fois sur 3 ici), rattrapé par la tolérance ; avec « Ok Jarvis. » en exemple, le texte est exact."]],
    notes: "Mesures refaites en direct : 10 requêtes vers Ollama par chaque adresse (2 secondes par requête avec localhost, 5 millisecondes avec 127.0.0.1), puis le mot d'activation avec et sans la phrase d'exemple, phrases jouées à voix haute : les décisions sont justes dans les deux cas, mais sans l'exemple Whisper écrit « Ok Jarvie » ; avec, « Ok Jarvis » exactement. Enfin quatre commandes complètes transcrites : « séance » devient « S symbole marque déposée » quand la phrase est dite seule." },
];

// ---------------------------------------------------------------- 1. titre
let s = slide("TITRE", "Introduction");
s.addText("J.A.R.V.I.S", { placeholder: "title" });
s.addText([{ text: "Preuves de fonctionnement", options: { breakLine: true, color: C.accent1, bold: true } },
  { text: "13 tests filmés sur le vrai PC, son compris", options: { breakLine: true } },
  { text: "Dan Ben Mergui · Epitech · décembre 2026", options: { fontSize: 14 } }], { placeholder: "body" });
ring(s, 9.3, 1.3, 3.6, C.accent6, 1, "Anneau extérieur");
s.addShape(pres.shapes.ARC, { x: 9.6, y: 1.6, w: 3.0, h: 3.0, angleRange: [200, 330], fill: { type: "none" },
  line: { color: C.accent1, width: 4 }, objectName: "Arc 1" });
s.addShape(pres.shapes.ARC, { x: 9.6, y: 1.6, w: 3.0, h: 3.0, angleRange: [20, 110], fill: { type: "none" },
  line: { color: C.accent1, width: 4 }, objectName: "Arc 2" });
s.addShape(pres.shapes.OVAL, { x: 10.95, y: 2.95, w: 0.3, h: 0.3, fill: { color: C.accent1 }, line: { color: C.accent1 },
  objectName: "Point central" });
s.addNotes("Ce dossier rassemble 13 tests de Jarvis filmés sur mon PC, écran et son du système. Chaque vidéo montre une fonction, avec des vérifications automatiques en vert.");

// ---------------------------------------------------------------- 2. méthode
s = slide("CONTENU", "Introduction");
s.addText("Comment ces preuves ont été faites", { placeholder: "title" });
const methode = [
  ["Filmé", "Écran principal + son du PC capturés ensemble (ffmpeg + WASAPI loopback), calés à 0,05 s près.", C.accent1],
  ["Vérifié", "Le script de test contrôle le résultat réel : processus, API Spotify, nvidia-smi, fichiers. En vert dans la vidéo.", C.accent2],
  ["Tracé", "Chaque test laisse un journal horodaté : transcription, outils appelés, réponses (preuves/logs).", C.accent3],
];
methode.forEach(([h, b, col], i) => {
  const x = 0.6 + i * 4.13;
  card(s, x, 1.45, 3.83, 2.9, "Carte " + h);
  ring(s, x + 0.35, 1.75, 0.55, col, 2.5, "Anneau " + h);
  text(s, h, { x: x + 0.35, y: 2.5, w: 3.2, h: 0.45, fontSize: 20, bold: true, color: col, objectName: "Titre " + h });
  text(s, b, { x: x + 0.35, y: 3.0, w: 3.2, h: 1.25, fontSize: 14, objectName: "Texte " + h });
});
card(s, 0.6, 4.65, 12.12, 1.95, "Carte simulation");
text(s, "Une seule chose est simulée : la voix de l'utilisateur", { x: 0.95, y: 4.9, w: 11.4, h: 0.45, fontSize: 18,
  bold: true, color: C.accent3, objectName: "Titre simulation" });
text(s, "Les phrases sont dites par la voix de synthèse Windows « Hortense » et injectées à la place du micro (elles sont aussi jouées : on les entend). Tout le reste est réel : détection de « Ok Jarvis » (Silero + Whisper), transcription Whisper, choix des outils par Qwen3 8B, actions sur le PC, voix Piper. Aucun code de test dans Jarvis : un harnais externe remplace seulement l'entrée micro.",
  { x: 0.95, y: 5.4, w: 11.4, h: 1.1, fontSize: 14, objectName: "Texte simulation" });
s.addNotes("Pour pouvoir filmer sans parler moi-même, la voix de l'utilisateur est une voix de synthèse injectée à la place du micro. Elle passe par exactement le même chemin qu'une vraie voix. Tout le reste est réel et vérifié par le script.");

// ---------------------------------------------------------------- 3. stack
s = slide("CONTENU", "Stack et intentions");
s.addText("La stack, et pourquoi chaque brique", { placeholder: "title" });
const stack = [
  ["Voix → texte", "faster-whisper large-v3-turbo (GPU)", "« small » écrivait « Jervis » ; turbo transcrit noms et chiffres en ~0,3 s"],
  ["« Ok Jarvis »", "Silero VAD + premier jet Whisper", "aucun modèle openwakeword pour cette phrase"],
  ["Cerveau", "Qwen3 8B · Ollama · outils natifs", "98 % d'appels natifs mesurés (Qwen2.5 : 59 %), 7 Go de VRAM"],
  ["Raccourcis", "expressions régulières", "ordres simples et interdits sans le modèle : 0 erreur, ~0 ms"],
  ["Garde-fous", "verdict par outil + parseur PowerShell", "la sécurité ne dépend pas du prompt"],
  ["Texte → voix", "Piper fr_FR-tom (hors ligne)", "edge-tts envoyait chaque réponse à Microsoft (et erreur 403)"],
  ["Applis", "UI Automation, éléments nommés", "les clics à coordonnées visaient le mauvais contact"],
  ["Spotify · Agenda", "Web API · Calendar v3, OAuth PKCE", "pas de secret en clair ; jetons chiffrés par DPAPI"],
  ["Interface", "customtkinter, 2 threads + files", "la fenêtre ne se fige jamais pendant une action"],
  ["Mémoire · PC", "SQLite · psutil, nvidia-smi", "tout reste sur la machine"],
];
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.accent1, fill: { color: HEX.dk2 } } });
s.addTable([[hdr("Brique"), hdr("Choix"), hdr("Pourquoi (problème rencontré)")],
  ...stack.map((r, i) => r.map((c, j) => ({ text: c, options: { color: j === 0 ? HEX.lt1 : (j === 1 ? HEX.accent1 : HEX.lt2),
    bold: j === 0, fill: { color: i % 2 ? HEX.dk1 : HEX.dk2 } } })))],
  { x: 0.6, y: 1.35, w: 12.12, colW: [2.1, 4.0, 6.02], fontSize: 13, fontFace: THEME.bodyFontFace,
    // marges en pouces : pptxgenjs les lit en points seulement si la première vaut 1 ou plus
    border: { type: "none" }, rowH: 0.47, valign: "middle", margin: [0.04, 0.11, 0.04, 0.11], objectName: "Tableau stack" });
s.addNotes("Chaque brique a été choisie après un problème concret. Tout tourne en local ; seuls le web demandé, Spotify et Google Agenda passent par internet.");

// ---------------------------------------------------------------- 4. intentions (benchmark par catégorie)
const bench = DATA["console_12_benchmark_agent"] || "";
const cats = [];
bench.split(/\r?\n/).forEach((l) => {
  const m = l.match(/^\s{2}(\S.*?)\s+(\d+)\/(\d+)\s*$/);
  if (m) cats.push({ name: m[1].trim(), ok: +m[2], total: +m[3] });
});
const head = (bench.match(/Modèle (\S+) : ([\d.,]+) % \((\d+)\/(\d+)\).*?appels natifs ([\d.,]+) %.*?latence moyenne (\d+) ms/) || []);
s = slide("CONTENU", "Stack et intentions");
s.addText("Les intentions comprises, mesurées une par une", { placeholder: "title" });
if (cats.length) {
  s.addChart(pres.charts.BAR, [{ name: "Bons choix (%)", labels: cats.map((c) => c.name + " (" + c.ok + "/" + c.total + ")"),
    values: cats.map((c) => Math.round(1000 * c.ok / c.total) / 10) }], {
    x: 0.6, y: 1.3, w: 7.6, h: 5.5, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd",
    dataLabelColor: HEX.lt1, dataLabelFontSize: 10, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0",
    catAxisLabelColor: HEX.lt1, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valAxisMaxVal: 110, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    showLegend: false, showTitle: true, title: "Premier outil choisi avec ses arguments, par famille (%)", titleColor: HEX.lt2,
    titleFontSize: 12, titleFontFace: "+mn-lt", barGapWidthPct: 45, objectName: "Graphique intentions" });
}
const big = [
  [head[2] ? head[2].replace(".", ",") + " %" : "—", "de bons choix au benchmark rejoué (" + (head[3] || "?") + "/" + (head[4] || "?") + ")", C.accent1],
  [head[5] ? head[5].replace(".", ",") + " %" : "—", "d'appels d'outils natifs", C.accent2],
  [head[6] ? head[6] + " ms" : "—", "en moyenne pour choisir l'outil", C.accent3],
];
big.forEach(([v, l, col], i) => {
  text(s, v, { x: 8.7, y: 1.45 + i * 1.75, w: 4.0, h: 0.85, fontSize: 44, bold: true, color: col, fontFace: THEME.headFontFace,
    objectName: "Chiffre " + i });
  text(s, l, { x: 8.7, y: 2.3 + i * 1.75, w: 4.0, h: 0.6, fontSize: 14, color: C.background2, objectName: "Légende " + i });
});
s.addNotes("Le benchmark couvre 17 familles d'intentions : réponses directes, interdits, applications, interface, web, Steam, son, Spotify, bureau, mémoire, système, minuteurs, messages, demandes en plusieurs étapes, suivi de conversation, listes de tâches et agenda. Ces chiffres viennent du benchmark relancé pendant l'enregistrement de la preuve 12.");

// ---------------------------------------------------------------- 5-6. problèmes -> choix -> résultat
const PROBLEMS = [
  [["Classifieur à liste fermée : 99,3 %, mais ni enchaîner, ni lire, ni répondre", "Agent à outils : il appelle, lit le résultat, recommence (12 étapes au plus)", "« pause, attends 5 s, suivante » en une phrase", "05"],
   ["Un 8B rate des ordres simples (« mets un pouce » → vidéo suivante)", "Commandes directes par regex, mêmes outils et garde-fous", "heure donnée en quelques ms, sans modèle", "09"],
   ["Qwen2.5 7B : 59 % d'appels natifs, annonce « je ferme » sans agir", "Qwen3 8B, think: false ; appels écrits en texte récupérés ; relance", "98 % d'appels natifs au benchmark rejoué", "12"],
   ["Qwen3.5 9B très bon… mais 4 à 16 s par étape", "Écarté : trop lent pour une conversation à la voix", "~0,5 s par étape avec Qwen3 8B (507 ms mesurés)", "12"],
   ["Prénom inventé (« Lucas ») ou lu dans un titre de fenêtre", "Mémoire dans le prompt + filtre du code sur « tu t'appelles X »", "« je ne connais pas ton prénom »", "08"],
   ["Template Qwen d'Ollama : appels passés cachés si le texte n'est pas vide", "Messages d'appel enregistrés avec un texte vide", "« ferme-la » compris ; suivi 1/6 → 4/6", "01"]],
  [["Pas de modèle « Ok Jarvis » ; Whisper entendait « Ok, j'ai revu »", "Silero découpe la parole ; premier jet Whisper avec « Ok Jarvis. » pour exemple", "réveils et faux réveils mesurés", "13"],
   ["« localhost » sous Windows : IPv6 d'abord, Ollama n'y écoute pas", "Adresse 127.0.0.1 dans config.yaml", "écart mesuré en direct", "13"],
   ["Le modèle peut proposer n'importe quelle commande", "Verdict par outil dans le code ; parseur PowerShell", "refus en 3 ms ; 8/8 scripts dangereux refusés", "03"],
   ["Message tapé dans le mauvais salon, puis « envoyé » malgré l'échec", "Outil Discord dédié, destination relue, confirmation vocale", "envoi à loler2 confirmé et corrigé", "04"],
   ["Spotify invisible pour UI Automation au démarrage", "Web API + OAuth PKCE, lecture vérifiée", "lecture contrôlée par l'API", "05"],
   ["7 Go de VRAM pris en permanence par le modèle", "Veille : keep_alive: 0 ; préchargé au réveil", "mémoire libérée mesurée (nvidia-smi)", "10"]],
];
PROBLEMS.forEach((rows, k) => {
  s = slide("CONTENU", "Problèmes et choix");
  s.addText(k === 0 ? "Problèmes rencontrés → choix : comprendre et agir" : "Problèmes rencontrés → choix : voix, sécurité, intégrations",
    { placeholder: "title" });
  rows.forEach(([pb, ch, res, proof], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.13, y = 1.35 + row * 2.75;
    card(s, x, y, 3.83, 2.5, "Carte " + (k * 6 + i + 1));
    badge(s, x + 3.05, y + 0.18, proof, C.accent1, "Preuve " + proof + " carte " + (k * 6 + i + 1));
    text(s, pb, { x: x + 0.25, y: y + 0.2, w: 2.7, h: 0.85, fontSize: 13, bold: true, color: C.accent3,
      objectName: "Problème " + (k * 6 + i + 1) });
    text(s, "→ " + ch, { x: x + 0.25, y: y + 1.08, w: 3.35, h: 0.78, fontSize: 13, objectName: "Choix " + (k * 6 + i + 1) });
    text(s, "✓ " + res, { x: x + 0.25, y: y + 1.9, w: 3.35, h: 0.5, fontSize: 12, color: C.accent2,
      objectName: "Résultat " + (k * 6 + i + 1) });
  });
  s.addNotes("Chaque carte : en orange le problème rencontré pendant le développement, en blanc le choix fait, en vert le résultat, et dans l'anneau le numéro de la preuve filmée qui le montre.");
});

// ---------------------------------------------------------------- 7. intercalaire
s = slide("SECTION", "Preuves filmées");
s.addText("13 preuves filmées", { placeholder: "title" });
s.addText("Chaque diapositive : la vidéo (cliquer pour lire, son compris), ce qui a été vérifié automatiquement, et le choix technique qu'elle illustre.",
  { placeholder: "body" });
s.addNotes("Les vidéos sont intégrées au fichier : on les lit directement dans PowerPoint. Les mêmes fichiers sont dans preuves/videos.");

// ---------------------------------------------------------------- 8-20. une diapositive par preuve
PROOFS.forEach((p) => {
  const d = DATA[p.file];
  s = slide("CONTENU", "Preuves filmées");
  s.addText([{ text: p.id + "  ", options: { color: C.accent1 } }, { text: p.title }], { placeholder: "title" });
  text(s, p.intent, { x: 0.6, y: 1.08, w: 8.1, h: 0.4, fontSize: 15, italic: true, color: C.background2,
    objectName: "Intention" });
  if (!d) {
    card(s, 0.6, 1.65, 8.1, 3.39, "Vidéo manquante");
    text(s, "Vidéo non enregistrée", { x: 0.9, y: 3.1, w: 7.5, h: 0.5, fontSize: 18, color: C.accent3, align: "center" });
    s.addNotes(p.notes);
    return;
  }
  s.addMedia({ type: "video", path: d.video, x: 0.6, y: 1.65, w: 8.1, h: 3.39, cover: img64(d.poster_small),
    objectName: "Vidéo " + p.id });
  text(s, "videos/" + path.basename(d.video) + " · " + fmtDur(d.duration) + " · son compris", {
    x: 0.6, y: 5.1, w: 8.1, h: 0.3, fontSize: 10, color: C.background2, objectName: "Fichier vidéo" });
  // échanges : phrases de l'utilisateur et réponses de Jarvis
  const lines = [];
  for (const e of d.dialogue) {
    if (e.who.startsWith("Vous")) lines.push({ who: "VOUS", text: e.text });
    else if (e.who === "Jarvis" && lines.length && !lines[lines.length - 1].done) {
      lines[lines.length - 1].reply = e.text.split("\n")[0];
      lines[lines.length - 1].done = true;
    }
  }
  const runs = [];
  lines.slice(0, p.fixed ? 3 : 4).forEach((l, i, arr) => {
    runs.push({ text: "VOUS  ", options: { bold: true, color: C.accent1 } });
    runs.push({ text: short(l.text, 80), options: { breakLine: true } });
    if (l.reply) {
      runs.push({ text: "JARVIS  ", options: { bold: true, color: C.background2 } });
      runs.push({ text: short(l.reply, 95), options: { color: C.background2, breakLine: i < arr.length - 1 } });
    }
  });
  if (p.fixed) { // défaut trouvé par le test, corrigé, puis test refilmé
    text(s, [{ text: "✓ Trouvé en filmant : ", options: { bold: true } }, { text: p.fixed }],
      { x: 0.6, y: 6.5, w: 8.1, h: 0.4, fontSize: 11, color: C.accent2, objectName: "Défaut corrigé" });
  }
  if (runs.length) {
    text(s, runs, { x: 0.6, y: 5.45, w: 8.1, h: p.fixed ? 1.0 : 1.45, fontSize: 10, paraSpaceAfter: 0, objectName: "Échanges" });
  } else if (DATA["console_" + p.file] || p.id === "11" || p.id === "12" || p.id === "13") {
    const cons = DATA["console_" + { "11": "11_tests_unitaires", "12": "12_benchmark_agent", "13": "13_mesures" }[p.id]] || "";
    const cmd = cons.split(/\r?\n/)[0] || "";
    text(s, [{ text: short(cmd.replace(/^PS .*?> /, "> "), 110), options: { color: C.accent1, breakLine: true } },
      { text: "Sortie complète : preuves/logs/" + { "11": "11_tests_unitaires", "12": "12_benchmark_agent", "13": "13_mesures" }[p.id] + ".txt",
        options: { color: C.background2 } }],
    { x: 0.6, y: 5.45, w: 8.1, h: 0.8, fontSize: 12, fontFace: "Consolas", objectName: "Commande" });
  }
  // vérifications automatiques
  card(s, 9.0, 1.65, 3.72, 2.75, "Carte vérifications");
  text(s, "Vérifié automatiquement", { x: 9.22, y: 1.8, w: 3.3, h: 0.35, fontSize: 14, bold: true, color: C.accent2,
    objectName: "Titre vérifications" });
  const many = d.checks.length > 5;  // 6 vérifications : textes plus courts pour tenir dans la carte
  const checks = d.checks.slice(0, 6).map((c, i, arr) => ({ text: shortWords(c.text, many ? 72 : 92),
    options: { bullet: { code: "2713" }, breakLine: i < arr.length - 1 } }));
  if (checks.length) {
    text(s, checks, { x: 9.22, y: 2.2, w: 3.32, h: 2.1, fontSize: many ? 10 : d.checks.length > 4 ? 10.5 : 11.5,
      paraSpaceAfter: many ? 2 : 3, objectName: "Vérifications" });
  }
  // choix technique
  card(s, 9.0, 4.55, 3.72, 2.3, "Carte choix");
  const runsC = [];
  p.choice.forEach(([h, b], i) => {
    runsC.push({ text: h + " : ", options: { bold: true, color: i === 0 ? C.accent3 : C.accent1 } });
    runsC.push({ text: b, options: { breakLine: i < p.choice.length - 1 } });
  });
  text(s, runsC, { x: 9.22, y: 4.7, w: 3.32, h: 2.05, fontSize: 11.5, paraSpaceAfter: 6, objectName: "Choix technique" });
  s.addNotes(p.notes);
});

// ---------------------------------------------------------------- 21. résultats
s = slide("CONTENU", "Bilan");
s.addText("Résultats mesurés pendant les tests", { placeholder: "title" });
const R = JSON.parse(fs.readFileSync(path.join(HERE, "_travail", "resultats.json"), "utf8"));
R.stats.forEach(([v, l, col], i) => {
  const x = 0.6 + (i % 3) * 4.13, y = 1.4 + Math.floor(i / 3) * 2.75;
  card(s, x, y, 3.83, 2.45, "Carte résultat " + i);
  text(s, v, { x: x + 0.3, y: y + 0.3, w: 3.3, h: 0.95, fontSize: 40, bold: true, color: C[col], fontFace: THEME.headFontFace,
    objectName: "Valeur " + i });
  text(s, l, { x: x + 0.3, y: y + 1.3, w: 3.3, h: 0.95, fontSize: 14, color: C.background2, objectName: "Libellé " + i });
});
s.addNotes("Tous ces chiffres viennent des enregistrements de ce dossier, pas de la documentation.");

// ---------------------------------------------------------------- 22. limites
s = slide("CONTENU", "Bilan");
s.addText("Limites constatées pendant les tests", { placeholder: "title" });
R.limits.forEach(([h, b], i) => {
  const y = 1.4 + i * 1.12;
  ring(s, 0.6, y + 0.08, 0.5, C.accent3, 2, "Anneau limite " + i);
  text(s, h, { x: 1.35, y, w: 11.3, h: 0.4, fontSize: 16, bold: true, color: C.accent3, objectName: "Limite " + i });
  text(s, b, { x: 1.35, y: y + 0.42, w: 11.3, h: 0.6, fontSize: 13, color: C.background1, objectName: "Détail limite " + i });
});
s.addNotes("Ces limites ont été observées pendant les enregistrements eux-mêmes ; elles indiquent les prochaines améliorations.");

// ---------------------------------------------------------------- 23. défauts trouvés en filmant
s = slide("CONTENU", "Bilan");
s.addText("Défauts trouvés en filmant, puis corrigés", { placeholder: "title" });
(R.defects || []).slice(0, 4).forEach(([h, symptom, cause, fix, after, proof], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.35 + Math.floor(i / 2) * 2.85;
  card(s, x, y, 5.95, 2.65, "Carte défaut " + i);
  text(s, [{ text: proof + "  ", options: { color: C.accent1 } }, { text: h }],
    { x: x + 0.25, y: y + 0.15, w: 5.45, h: 0.4, fontSize: 15, bold: true, color: C.accent3, objectName: "Défaut " + i });
  const rows = [["Avant", symptom, C.background1], ["Cause", cause, C.background1], ["Correction", fix, C.background1],
    ["Après", after, C.accent2]];
  text(s, rows.flatMap(([k, v, col], j) => [
    { text: k + " : ", options: { bold: true, color: j === 3 ? C.accent2 : C.background2 } },
    { text: v, options: { color: col, breakLine: j < rows.length - 1 } }]),
  { x: x + 0.25, y: y + 0.58, w: 5.45, h: 2.0, fontSize: 10.5, paraSpaceAfter: 3, objectName: "Détail défaut " + i });
});
s.addNotes("Ces défauts sont apparus pendant les enregistrements : les vérifications automatiques (API Spotify, journal des outils) les ont révélés alors que Jarvis annonçait autre chose. Ils ont été corrigés dans le code de Jarvis, avec " + (R.added_tests || 0) + " tests unitaires de plus (241 au total, tous réussis), puis les preuves 05 et 07 ont été refilmées. Les prises d'avant correction restent dans videos/_echecs.");

// ---------------------------------------------------------------- 23. conclusion
s = slide("TITRE", "Bilan");
s.addText("Ça marche, et c'est vérifié", { placeholder: "title" });
s.addText([{ text: "13 vidéos, journaux horodatés, vérifications automatiques", options: { breakLine: true } },
  { text: (R.defects || []).length + " défauts trouvés en filmant, corrigés, puis refilmés", options: { breakLine: true } },
  { text: "Tout est dans le dossier preuves/ : videos, captures, logs, outils", options: { color: C.accent1 } }],
  { placeholder: "body" });
ring(s, 9.3, 1.3, 3.6, C.accent6, 1, "Anneau extérieur");
s.addShape(pres.shapes.ARC, { x: 9.6, y: 1.6, w: 3.0, h: 3.0, angleRange: [0, 359], fill: { type: "none" },
  line: { color: C.accent2, width: 4 }, objectName: "Anneau vert" });
text(s, "✓", { x: 9.6, y: 1.6, w: 3.0, h: 3.0, fontSize: 80, bold: true, color: C.accent2, align: "center", valign: "middle",
  objectName: "Coche" });
s.addNotes("Pour refaire un test : preuves/outils/scenarios.py, avec le numéro du test. Les vidéos et les journaux sont dans le dossier preuves.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("→", OUT);
})();
