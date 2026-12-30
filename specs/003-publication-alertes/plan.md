# Implementation Plan: Publication du digest et alertes

**Branch**: `003-publication-alertes` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Donner à chaque run un résultat parmi cinq, puis écrire le flux RSS : le dernier bulletin et, en premier, l'alerte de panne ou de
silence en cours.

Approche : deux modules, sans dépendance de plus. `resultat.py` décide, par des fonctions pures. `publication.py` met en forme et
tient à jour l'état. Le flux est reconstruit en entier à chaque run, à partir d'`etat.json`.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: aucune de plus ; `xml.etree` et `html`, de la bibliothèque standard

**Storage**: clés `bulletin`, `panne` et `runs` ajoutées à `etat.json` ; le flux dans `site/feed.xml`

**Testing**: `unittest`, sans réseau ni LLM ; flux relu par `feedparser`

**Target Platform**: GitHub Actions (Linux) et GitHub Pages ; macOS pour le développement ; lecteur NetNewsWire

**Project Type**: pipeline en ligne de commande

**Performance Goals**: aucun ; l'écriture d'un flux est instantanée

**Constraints**: un seul bulletin dans le flux ; aucun texte externe actif ; flux toujours valide

**Scale/Scope**: 140 articles nouveaux au plus par bulletin, un lecteur

Aucun point « NEEDS CLARIFICATION ». Deux essais manuels restent à faire une fois le code écrit : NetNewsWire et validateur RSS
([quickstart.md](./quickstart.md)).

## Constitution Check

*GATE: vérifié avant la recherche, puis de nouveau après la conception. Aucun écart.*

| Principe | Conformité |
|---|---|
| I. Zéro infrastructure | Un fichier statique servi par Pages ; état dans `etat.json` |
| II. Indépendance du modèle | Aucun appel LLM ; les textes de la synthèse sont traités comme non fiables |
| III. Coût plafonné | Sans objet : aucun appel payant |
| IV. Aucune panne silencieuse | Cinq résultats distincts ; alerte dès le premier échec ; alerte après 2 journées sans bulletin |
| V. Aucun article perdu en silence | Tout sujet retenu figure au bulletin, même sans texte ; un run en échec ne publie rien |
| VI. Simplicité | Aucune dépendance ; le silence et l'action attendue se déduisent, ils ne sont pas stockés |

Les règles liées aux principes IV et V sont couvertes par des tests automatisés ([quickstart.md](./quickstart.md)).

**Usage des données conservées** (principe VI) :

| Donnée | Usage |
|---|---|
| Bulletin : identifiant, date, titre, HTML | Le garder tel quel jusqu'au suivant (FR-003) ; décompte du silence (FR-025) |
| Panne : début, cause initiale, dernière cause et son détail, nombre de runs, lien | Alerte unique (FR-012, FR-013) |
| Runs de 30 jours : date et résultat | Décompte et texte de l'alerte de silence (FR-025) ; liste des runs et créneaux (spec 004, FR-007 et FR-016) |

## Project Structure

### Documentation (this feature)

```text
specs/003-publication-alertes/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── publication.md     # fonctions offertes à la spec 004
│   └── flux.md            # contenu du flux RSS et HTML des entrées
└── tasks.md               # créé par /speckit-tasks
```

### Source Code (repository root)

```text
reglages.py            # + adresse du site, seuil du silence, durée de conservation des runs
resultat.py            # les cinq résultats, les causes d'échec et l'action attendue pour chacune
publication.py         # bulletin, suivi des pannes et des runs, alertes, écriture du flux
site/feed.xml          # le flux, créé par le premier run enregistré (spec 004)
tests/
├── exemple_flux.py    # écrit un flux d'exemple, pour l'essai dans un lecteur RSS
├── test_resultat.py
└── test_publication.py
```

**Structure Decision**: modules à la racine, comme pour les specs 001 et 002. L'assemblage du run, le journal, le commit et la mise
en ligne reviennent à la spec 004.

## Complexity Tracking

Aucun écart à justifier.
