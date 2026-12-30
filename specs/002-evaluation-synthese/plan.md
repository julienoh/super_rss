# Implementation Plan: Notation et synthèse par LLM

**Branch**: `002-evaluation-synthese` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Lire la page de chaque article, le noter par points d'après les réponses d'un LLM, regrouper les articles d'un même
événement, puis rédiger une synthèse par sujet, avec 446 appels et 1 $ au plus par run.

Approche : quatre modules et une seule dépendance de plus. Le LLM répond à des questions ; le code calcule les notes, compte les
sources, choisit les sujets et contrôle chaque réponse. Le calcul et l'extraction viennent de `mesure.py`, déjà éprouvé sur le
jeu de référence, qui les importera ensuite.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: `trafilatura` 2.4.0 (texte des pages), en plus de `feedparser` ; appels LLM par `urllib`, sans SDK

**Storage**: clé `sujets` ajoutée à `etat.json` ; aucun autre fichier

**Testing**: `unittest`, sans réseau externe ni LLM ; faux service OpenRouter et fausses pages sur un serveur local

**Target Platform**: GitHub Actions (Linux) ; macOS pour le développement

**Project Type**: pipeline en ligne de commande

**Performance Goals**: dernière page ouverte avant 8 minutes, dernière notation lancée avant 20, dernier appel avant 25

**Constraints**: 446 appels et 1 $ par run, 10 appels en même temps, 60 s par appel, 15 s et 3 Mo par page

**Scale/Scope**: environ 150 articles par jour, 257 au premier run (mesure du 2026-12-30), 400 au plus

Aucun point « NEEDS CLARIFICATION ». Les essais payants sont faits ; il reste à refaire la mesure de SC-008
sur la dernière consigne de notation ([research.md](./research.md), R14).

## Constitution Check

*GATE: vérifié avant la recherche, puis de nouveau après la conception. Aucun écart.*

| Principe | Conformité |
|---|---|
| I. Zéro infrastructure | Modules lancés par GitHub Actions ; mémoire des sujets dans `etat.json` |
| II. Indépendance du modèle | Trois rôles décrits dans `reglages.py` ; seul `llm.py` connaît OpenRouter ; toute réponse est contrôlée |
| III. Coût plafonné | Appels, tentatives, taille des réponses, durée et dépense bornés dans `llm.py` ; arrêt à la première erreur fatale |
| IV. Aucune panne silencieuse | Échecs de contenu, de service, arrêts et reports distincts, chacun journalisé avec sa cause |
| V. Aucun article perdu en silence | Chaque article transmis finit traité, en échec ou reporté ; `memoriser` n'est appelé que si un bulletin paraît |
| VI. Simplicité | Une dépendance, aucun SDK, aucun fichier d'état de plus ; `mesure.py` et le pipeline partagent le même code |

Les règles liées aux principes III, IV et V sont couvertes par des tests automatisés ([quickstart.md](./quickstart.md)).

**Usage des données conservées et des compteurs** (principe VI) :

| Donnée | Usage |
|---|---|
| Sujets publiés : titre, texte, conséquence explicite | Rapprochement (FR-026) et suite d'un événement (FR-029) |
| Articles d'un sujet publié : adresse, source, note, payant, date | Ligne « Déjà paru » (spec 003, FR-023 et FR-027), nombre d'articles (FR-028), retrait après 14 jours (FR-027) |
| Dépense et nouvelles tentatives du run | Plafonds de FR-043 et FR-014 ; non conservées |
| Détail des appels | Journal du run (spec 004, FR-008, parties 4 et 8) ; non conservé dans l'état |

## Project Structure

### Documentation (this feature)

```text
specs/002-evaluation-synthese/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── evaluation.md      # fonctions offertes aux specs 003 et 004
│   └── prompts.md         # fichiers de consigne et format des réponses
└── tasks.md               # créé par /speckit-tasks
```

### Source Code (repository root)

```text
reglages.py         # + modèles, points, seuils, limites
collecte.py         # la limite de temps de telecharger devient une fonction partagée
pages.py            # lecture protégée des pages, extraction et contrôle du texte
llm.py              # seul module qui appelle OpenRouter : vérification, appels, erreurs, plafonds
notation.py         # technologies suivies, contrôle des réponses, points, note
sujets.py           # regroupement, sélection, synthèse, mémoire des sujets, enchaînement des étapes
prompts/            # notation.txt, regroupement.txt, synthese.txt
requirements.txt    # + trafilatura==2.4.0
docs/jeu-reference/
├── mesure.py       # importe le calcul, l'extraction et les appels du pipeline
└── pieges.json     # articles piégés et leur version saine, pour l'essai manuel de FR-032
tests/
├── faux_llm.py     # faux service OpenRouter, commun aux tests
├── test_pages.py
├── test_llm.py
├── test_notation.py
└── test_sujets.py
```

**Structure Decision**: modules à la racine, comme pour la spec 001. `sujets.evaluer` enchaîne les étapes de cette spec ;
le run complet, son résultat et son journal reviennent aux specs 003 et 004.

## Complexity Tracking

Aucun écart à justifier.
