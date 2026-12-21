# Notes pour les plans

Choix techniques et leçons issus de `veille` et de son audit du 2026-12-21. Les specs décrivent le
comportement ; ces notes servent d'entrée à `/speckit-plan`. Une fois les quatre plans écrits, ce fichier
est supprimé : les décisions retenues vivent alors dans les `research.md`.

## Général

- Python 3.12, tests avec `unittest`, appels HTTP et LLM remplacés par des doublures.
- Deux dépendances visées : `feedparser` et `feedgen`. Ni `httpx`, ni SDK `openai` ou `anthropic`.
- Une fonction par étape autour d'un bilan de run, au lieu d'une fonction d'orchestration de 300 lignes.

## Spec 001 — Collecte

- Télécharger avec `urllib` et les en-têtes de `feedparser` : schneier.com refuse `httpx` (403).
- `feedparser` ne lève pas d'erreur sur un flux illisible ; il faut lire `bozo`. `bozo` avec des entrées
  n'est qu'un avertissement.
- Pas de `pending.json` : la fenêtre de 72 h et la mémoire des articles traités suffisent. Seul ajout, un
  petit compteur d'échecs par article ; sans lui, un article qui échoue toujours reviendrait indéfiniment et
  pourrait, seul un jour calme, mettre chaque run en échec.
- Télécharger les sources avec quelques threads : 44 sources à 15 s d'attente prendraient jusqu'à 11 minutes
  l'une après l'autre, sur les 20 disponibles.
- Copier `sources.opml` depuis `veille`. À vérifier avant : Microsoft AI, VentureBeat, AI News (en erreur)
  et The DFIR Report (muette).

## Spec 002 — Évaluation et synthèse

- Un appel POST en `urllib` vers OpenRouter ; classer les erreurs sur le code HTTP, ou sur
  `error.code` quand la réponse HTTP 200 contient une erreur.
  - Fatales : 401, 402, 404, et 403 par défaut (dont la limite de dépense de la clé, `metadata.limit_source`).
  - Propres à l'article, sans nouvelle tentative : 400, et 403 pour un contenu refusé
    (`metadata.error_type` : `content_policy_violation` ou `refusal`). Vérifier au moment du plan comment se
    présente un blocage pour injection de prompt, lui aussi en 403.
  - Passagères : 408, 409, 429, 5xx, délai, réseau.
- Vérifier la configuration (clé, noms de modèles renseignés) avant le premier appel.
- Mesurer les limites de 20 et 25 minutes depuis le début du job, tests compris : le workflow transmet
  l'heure de départ. 200 évaluations en 20 minutes laissent 6 s chacune ; mesurer la durée réelle pendant
  l'essai.
- Température 0. `finish_reason` permet de détecter une synthèse coupée.
- Une constante `MIN_SCORE = 3` ; retirer du prompt la section « Décision de lecture » et `decision`.
- Le budget est borné par construction (200 articles, un appel par catégorie) : pas de cas « budget épuisé ».
- Modèles de départ : `deepseek/deepseek-v4-flash` (filtrage) et `deepseek/deepseek-v4-pro` (synthèse).

## Spec 003 — Publication

- Produire l'annexe des scores directement en HTML, sans passer par du Markdown échappé.
- Règle de résultat dans une fonction pure, comme `outcome.py`.
- Identifiant d'alerte dérivé de la date de début de panne.

## Spec 004 — Exploitation

- Étape du digest en `continue-on-error`, enregistrement et déploiement, puis étape finale qui remet le run
  en échec.
- Détail par run en artefact GitHub Actions (rétention de 30 jours, sans purge à coder) ; résumé et erreurs
  versionnés, avec purge.
- `concurrency` sans annulation ; `git pull --rebase` avant le push.
- Flux et état dans un même commit ; déploiement de Pages seulement si le push a réussi.
- Utiliser une clé OpenRouter propre à super_rss, avec une limite de dépense, pour séparer les coûts.
- Vérifier les réglages de notification GitHub : un échec planifié est notifié selon ces réglages.
