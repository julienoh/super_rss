# Notes pour les plans

Choix techniques et leçons issus de `veille` et de son audit du 2026-12-21. Les specs décrivent le
comportement ; ces notes servent d'entrée à `/speckit-plan`. Une fois les quatre plans écrits, ce fichier
est supprimé : les décisions retenues vivent alors dans les `research.md`.

## Général

- Python 3.12, tests avec `unittest`, appels HTTP et LLM remplacés par des doublures.
- Trois dépendances visées : `feedparser`, `feedgen` et `trafilatura` (lecture des pages, spec 002). Ni `httpx`, ni SDK `openai` ou `anthropic`.
- Une fonction par étape autour d'un bilan de run, au lieu d'une fonction d'orchestration de 300 lignes.

## Spec 001 — Collecte

Choix faits et mesurés : [research.md](../specs/001-collecte-sources/research.md).

## Spec 002 — Notation et synthèse

Choix faits et mesurés : [research.md](../specs/002-evaluation-synthese/research.md). Les trois consignes sont dans
[prompts/](../prompts/).

## Spec 003 — Publication

- Une seule liste : sujets avec un élément stratégique, puis les autres, chaque groupe classé par jour, note, puis nombre
  d'articles (spec 003, FR-022), sans intertitre ni annexe des notes. Une entrée, sans `<ul>` ni `<li>` :
  `<details><summary><strong>5/5 - Titre (2)</strong></summary><p>Résumé stratégique.</p><p>Conséquence explicite : …</p>
  <p>Conséquence déduite IA : …</p><p>5/5 <a href="…">Source A</a> · 4/5 <a href="…">Source B</a></p></details>`. Les `<p>`
  gardent le titre et le texte séparés si le lecteur retire les balises de dépliage.
- Libellés des conséquences ajoutés par le code (spec 003, FR-026).
- Sujet qui revient : ajouter `<br>Déjà paru : 4/5 <a href="…">Source</a> (20/12) · …` avant le dernier `</p>` (spec 003,
  FR-023).
- Le dépliage fonctionne dans NetNewsWire, vérifié avec un seul `<p>` ; à revoir avec plusieurs. À retester en cas de changement de lecteur : `feedparser` retire
  `<summary>` mais garde `<details>`, ce qui masquerait les titres dans un lecteur qui filtre de la même façon.
- Notes, nombre d'articles et liens viennent du code, à partir des sujets formés avant la synthèse (spec 002). Construire le HTML directement, sans passer par du Markdown échappé.
- Règle de résultat dans une fonction pure, comme `outcome.py`.
- Identifiant d'alerte dérivé de la date de début de panne.

## Spec 004 — Exploitation

- Étape du digest en `continue-on-error`, enregistrement et déploiement, puis étape finale qui remet le run
  en échec.
- Nom du journal : `2026-12-22_11h47_0.031-USD.html`, fixé après le dernier appel et avant l'écriture du bulletin, qui
  contient son lien (spec 004, FR-021).
- Limite de longueur des textes : une seule constante, lue à la fois par l'extraction et par le journal.
- Journal : une page HTML statique par run, sans script, avec `<details>` pour les parties repliées, et une page
  `index.html` pour la liste des runs ; publiées par Pages avec le flux et purgées après 30 jours. Un artefact GitHub
  Actions ne convient pas : archive à télécharger, connexion requise. L'historique git garde les anciennes versions :
  mesurer la taille d'un journal pendant l'essai.
- Quatre `cron` avec `timezone: "Europe/Paris"` (à confirmer : fonction récente de GitHub), à une minute
  creuse, par exemple 6 h 17, 8 h 17, 10 h 17 et 11 h 47 : GitHub retarde ou abandonne surtout les runs prévus
  à l'heure pile. Le créneau en trop se reconnaît à la plus récente des dates
  de dernière lecture des sources, déjà enregistrées (spec 001, FR-014).
- `concurrency` sans annulation ; `git pull --rebase` avant le push.
- Flux et état dans un même commit ; déploiement de Pages seulement si le push a réussi.
- Utiliser une clé OpenRouter propre à super_rss, avec une limite de dépense, pour séparer les coûts.
- Vérifier les réglages de notification GitHub : un échec planifié est notifié selon ces réglages.
