# Implementation Plan: Collecte des sources et reprise

**Branch**: `001-collecte-sources` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Lire 41 flux RSS, transmettre à la notation les articles nouveaux ou mis à jour (50 par source, 400 par run), reprendre
d'eux-mêmes ceux qui n'ont pas abouti et signaler les sources à vérifier.

Approche : trois modules Python, une seule dépendance et un seul fichier d'état. Il n'y a pas de file d'attente : un article
non abouti revient parce qu'il n'est pas mémorisé comme traité et qu'il est encore dans son flux.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: `feedparser` 6.0.14 (analyse des flux) ; bibliothèque standard pour le reste

**Storage**: `etat.json` et `sources.opml`, versionnés dans le dépôt

**Testing**: `unittest`, sans réseau externe ni LLM ; serveur HTTP local pour les délais

**Target Platform**: GitHub Actions (Linux) ; macOS pour le développement

**Project Type**: pipeline en ligne de commande

**Performance Goals**: collecte en moins de 90 s même si aucune source ne répond (SC-006) ; 75 s mesurées

**Constraints**: 15 s par source, 10 sources en même temps, résultat indépendant de l'ordre des réponses

**Scale/Scope**: 41 sources, environ 2 700 entrées lues et 250 articles dans une fenêtre de 72 h (mesure du 2026-12-30)

Aucun point « NEEDS CLARIFICATION » : les choix et leurs mesures sont dans [research.md](./research.md).

## Constitution Check

*GATE: vérifié avant la recherche, puis de nouveau après la conception. Aucun écart.*

| Principe | Conformité |
|---|---|
| I. Zéro infrastructure | Un script et deux fichiers versionnés ; ni serveur ni base |
| II. Indépendance du modèle | Sans objet : cette partie n'appelle aucun LLM |
| III. Coût plafonné | Les plafonds de 50 et 400 s'appliquent avant toute notation (FR-010) |
| IV. Aucune panne silencieuse | Chaque source en erreur ou mal saisie est journalisée avec sa cause ; fichier de sources illisible : exception, donc run en échec |
| V. Aucun article perdu en silence | `cloturer` est le seul point qui marque un article comme traité ; chaque report et chaque abandon est journalisé |
| VI. Simplicité | Une dépendance, un fichier d'état, aucune file d'attente, aucune valeur stockée qui se déduit d'une autre |

Les règles liées aux principes III, IV et V sont couvertes par des tests automatisés
([quickstart.md](./quickstart.md)).

**Usage des données conservées et des compteurs** (principe VI) :

| Donnée | Usage |
|---|---|
| Articles traités | Ne pas les présenter deux fois (FR-005, FR-006) |
| Empreinte d'un article traité | Reconnaître une mise à jour (FR-017) |
| Compteur d'échecs | Abandonner un article au troisième échec (FR-008) |
| Dernière lecture d'une source | Début de la fenêtre (FR-004) et source défaillante (FR-012) |
| Dernier article d'une source | Source muette (FR-013) |
| Comptes du run : récupérés, déjà traités, mis à jour, doublons, abandonnés | Journal du run (spec 004, FR-008, partie 3) ; non conservés |

## Project Structure

### Documentation (this feature)

```text
specs/001-collecte-sources/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── collecte.md        # fonctions offertes aux specs 002 à 004
│   └── sources-opml.md    # format du fichier de sources
└── tasks.md               # créé par /speckit-tasks
```

### Source Code (repository root)

```text
sources.opml        # les sources suivies, seul fichier à modifier pour en ajouter ou en retirer
requirements.txt    # feedparser==6.0.14
reglages.py         # toutes les valeurs réglables, à un seul endroit
collecte.py         # sources, téléchargement, articles, sélection, santé des sources
etat.py             # lecture, clôture du run, écriture d'etat.json
etat.json           # créé par le premier run enregistré (spec 004)
tests/
├── flux.py          # faux flux et faux téléchargement, communs aux tests
├── test_collecte.py
└── test_etat.py
```

**Structure Decision**: modules à la racine, sans paquet, comme dans `veille`. `reglages.py` existe dès maintenant car la
spec 004 (US4) demande un seul endroit pour les réglages ; les specs suivantes y ajoutent les leurs. L'assemblage du run
complet revient à la spec 004.

## Complexity Tracking

Aucun écart à justifier.
