# Tasks: Collecte des sources et reprise

**Input**: Design documents from `/specs/001-collecte-sources/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obligatoires. La constitution exige des tests automatisés pour les principes III, IV et V. Dans chaque phase, les
tests s'écrivent d'abord et doivent échouer avant le code.

**Organization**: une phase par user story, dans l'ordre des priorités de la spec.

## Format: `[ID] [P?] [Story] Description`

- **[P]** : faisable en parallèle (autre fichier, aucune dépendance en cours)
- **[Story]** : user story concernée (US1 à US5)

Commande des tests, appelée « la suite » plus bas :
`uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests`

---

## Phase 1: Setup

- [X] T001 Créer `requirements.txt` avec la seule ligne `feedparser==6.0.14`, et ajouter `__pycache__/` à `.gitignore`
- [X] T002 [P] Créer `sources.opml` au format de contracts/sources-opml.md, à partir de `sources.opml` du dépôt public `julienoh/veille` : mêmes noms, mêmes adresses et même ordre, sans dossiers, sans les deux flux arXiv ni AI News, soit 41 sources
- [X] T003 [P] Créer `reglages.py` avec les constantes de cette spec, chacune suivie d'un commentaire qui l'explique et cite son exigence : fenêtre 72 h, 50 articles par source, 400 par run, délai 15 s, 10 lectures en même temps, mémoire 14 jours, abandon à 3 échecs, 5 échecs propres au plus, défaillante à 3 jours, muette à 30 jours, paramètres de suivi (research.md, R4)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: les types, la lecture du fichier de sources et le téléchargement, dont toutes les stories dépendent

- [X] T004 Créer `tests/flux.py`, outil commun aux tests : fabriquer le contenu d'un flux RSS ou Atom à partir d'une liste d'articles, fournir un faux `telecharger` à partir d'un dictionnaire adresse → contenu ou erreur, avec un ordre de réponse réglable, et une date de run fixe
- [X] T005 Dans `collecte.py`, définir l'exception `SourcesIllisibles` et les types, selon `data-model.md` : `Source.nom`, `Source.adresse`, `Source.defaut` ; `Article.identifiant`, `Article.titre`, `Article.adresse`, `Article.resume`, `Article.date`, `Article.source` ; `Collecte.articles`, `Collecte.reportes`, `Collecte.vus`, `Collecte.sources`, `Collecte.comptes`
- [X] T006 Dans `tests/test_collecte.py`, écrire les tests de `lire_sources` : nom et adresse, ordre conservé, sources dans des dossiers, `text` à défaut de `title`, chaque cas de source mal saisie, renvoyée avec son `defaut`, et chaque cas de fichier illisible, qui lève `SourcesIllisibles` avec sa cause (contracts/sources-opml.md, FR-001)
- [X] T007 Implémenter `lire_sources(chemin)` dans `collecte.py`, avec les contraintes de `data-model.md` sur `Source.nom`, `Source.adresse` et `Source.defaut`
- [X] T008 Dans `tests/test_collecte.py`, écrire les tests de `telecharger` avec un serveur HTTP local et un délai réduit : réponse simple, gzip non demandé, erreur 403, serveur muet et serveur qui envoie un octet à la fois (FR-003)
- [X] T009 Implémenter `telecharger(adresse, delai)` dans `collecte.py`, selon research.md (R1 et R2) : renvoie le contenu et l'erreur, l'un des deux étant vide, sans jamais lever d'exception

**Checkpoint**: la suite réussit ; chaque source peut être lue ou donner une cause d'erreur.

---

## Phase 3: User Story 1 - Recevoir chaque nouveauté une seule fois (Priority: P1) 🎯 MVP

**Goal**: transmettre chaque article nouveau de la fenêtre une seule fois, sauf s'il est mis à jour, toujours dans le même ordre.

**Independent Test**: deux collectes sur les mêmes flux de test, les articles de la première étant marqués comme traités ; la
seconde ne renvoie que les ajouts.

### Tests for User Story 1

- [X] T010 [US1] Dans `tests/test_collecte.py`, écrire les tests de l'identifiant (FR-016) : `utm_*` et autres paramètres de suivi, fragment, `http`, hôte en majuscules, autres paramètres conservés dans leur ordre et leur écriture, titre à défaut d'adresse web valide (`http://[invalide/x`)
- [X] T011 [US1] Dans `tests/test_collecte.py`, écrire les tests de `collecter` : scénarios 1 à 6 de l'US1 (FR-005, FR-017), deux entrées de même adresse et de titres différents qui ne font pas revenir l'article, même si la première est hors de la fenêtre, mais le font revenir si la version traitée disparaît, changement de balises ou d'espaces seulement, qui ne le fait pas revenir non plus, ordre des réponses sans effet, 41 sources muettes lues 10 à la fois au plus et en 5 vagues (FR-015, SC-006), article sans date, à la date invalide (les deux exemples de research.md, R3) ou daté après le run admis et classé en dernier, adresse et dates invalides journalisées, article sans adresse ni titre écarté et journalisé, départage à date égale, `etat` non modifié

### Implementation for User Story 1

- [X] T012 [US1] Implémenter dans `collecte.py` `identifier(adresse, titre)`, selon `data-model.md` (`Article.identifiant`) et research.md (R4), et `empreinte(titre, resume)`, selon `traites[].empreinte` de `data-model.md`
- [X] T013 [US1] Implémenter `lire_articles(contenu, source, maintenant)` dans `collecte.py` : analyse par `feedparser`, dates selon research.md (R5), et champs `Article.titre`, `Article.adresse`, `Article.resume` et `Article.date` conformes à `data-model.md` ; une adresse ou une date invalide, y compris une date que `feedparser` ignore sans erreur, est vidée et journalisée (research.md, R3)
- [X] T014 [US1] Implémenter `collecter(sources, etat, maintenant, telecharger=telecharger)` dans `collecte.py` : 10 lectures en même temps au plus, réponses traitées dans l'ordre du fichier (FR-015), puis étapes 1 à 4 de « Sélection des articles » de `data-model.md`, avec une fenêtre fixe de 72 heures et les articles mis à jour, dont `collecter` vide `Article.date` (FR-017) ; remplir `Collecte.articles`, `Collecte.vus` et `Collecte.comptes`, et garder l'erreur de chaque source dans `Collecte.sources`
- [X] T015 [US1] Ajouter à `collecte.py` le lancement direct : lire `sources.opml`, collecter avec un état vide, afficher les sources, les comptes et les articles choisis, sans rien enregistrer (contracts/collecte.md)

**Checkpoint**: `python collecte.py` affiche les articles des vrais flux, toujours à partir d'un état vide. Les tests prouvent
qu'une seconde collecte écarte les articles déjà traités.

---

## Phase 4: User Story 2 - Retrouver les articles après un incident (Priority: P1)

**Goal**: après un échec, un run manqué ou la panne d'une source, les articles reviennent d'eux-mêmes.

**Independent Test**: dix notations en échec, puis un run normal qui transmet de nouveau les dix articles.

### Tests for User Story 2

- [X] T016 [P] [US2] Dans `tests/test_etat.py`, écrire les tests de `charger` et `enregistrer` : fichier absent (mention), illisible (erreur journalisée), clés d'autres specs conservées, écriture interrompue qui laisse l'ancien fichier intact
- [X] T017 [US2] Dans `tests/test_etat.py`, écrire les tests de `cloturer`, pour chacune de ces lignes du tableau « Clôture du run » de `data-model.md` : articles traités, compteur d'échecs, `derniere_lecture` et dates d'apparition (FR-006 à FR-009 ; les autres lignes sont testées par T026, T030 et T031), plus : scénarios 3 à 6 de l'US2, abandon journalisé une seule fois, compteur supprimé quand l'article aboutit, empreinte remplacée seulement par un run non en échec, panne de 20 jours sans retour d'un article déjà traité et encore dans son flux
- [X] T018 [US2] Dans `tests/test_collecte.py`, écrire les tests de reprise : scénarios 1, 2, 7 et 8 de l'US2, article en échec repris hors de la fenêtre, et article abandonné non transmis, même s'il change (FR-004, FR-008, FR-017)

### Implementation for User Story 2

- [X] T019 [US2] Implémenter `charger(chemin)` et `enregistrer(etat, chemin)` dans `etat.py`, selon la structure d'`etat.json` de `data-model.md` et research.md (R8)
- [X] T020 [US2] Implémenter `cloturer(etat, collecte, traites, echecs, en_echec, maintenant)` dans `etat.py`, pour les champs `traites[].vu`, `traites[].empreinte`, `echecs[].nombre`, `echecs[].vu` et `sources[].derniere_lecture` définis dans `data-model.md`, selon son tableau « Clôture du run » (FR-006 à FR-009) : rafraîchir les dates d'apparition avant de purger (research.md, R7)
- [X] T021 [US2] Dans `collecter` de `collecte.py`, faire partir la fenêtre de chaque source 72 heures avant sa `derniere_lecture`, si elle en a une (FR-004), y garder les articles qui ont un compteur d'échecs inférieur à 3 (FR-008), et écarter les articles abandonnés en les comptant dans `Collecte.comptes`

**Checkpoint**: un article n'est perdu ni par un run en échec, ni par la panne d'une source ; un article bloquant est abandonné
au troisième échec.

---

## Phase 5: User Story 3 - Contenir les pics de volume (Priority: P2)

**Goal**: au plus 50 articles par source et 400 par run, sans perdre la trace des autres.

**Independent Test**: 800 articles, dont 300 d'une même source ; vérifier les deux plafonds, l'ordre et les reports.

### Tests for User Story 3

- [X] T022 [US3] Dans `tests/test_collecte.py`, écrire les tests des plafonds : scénarios 1 à 3 de l'US3, 800 articles dont 300 d'une source, motif de chaque report journalisé individuellement, article reporté absent des articles traités après `cloturer`

### Implementation for User Story 3

- [X] T023 [US3] Appliquer dans `collecter` de `collecte.py` l'étape 5 de « Sélection des articles » de `data-model.md` : `Collecte.articles` limité, `Collecte.reportes` rempli avec son motif, chaque report journalisé (FR-010, FR-011)

**Checkpoint**: aucun run ne transmet plus de 400 articles, quel que soit le volume.

---

## Phase 6: User Story 4 - Savoir quelles sources ne fonctionnent plus (Priority: P2)

**Goal**: distinguer une source en panne d'une source sans actualité, sans bloquer les autres.

**Independent Test**: une source en erreur, une muette et une saine sur plusieurs runs ; vérifier l'état de chacune.

### Tests for User Story 4

- [X] T024 [US4] Dans `tests/test_collecte.py`, écrire les tests d'erreur : source inaccessible, réponse vide, contenu illisible, page HTML bien formée à la place du flux, exception pendant l'analyse ; chaque cause est journalisée et les autres sources sont lues ; flux imparfait mais utilisable et flux valide mais vide ne sont pas en erreur
- [X] T025 [US4] Dans `tests/test_collecte.py`, écrire les tests d'état : scénarios 2 à 5 de l'US4 (FR-012, FR-013), limites de 3 et 30 jours, flux sans date, premier passage d'un flux vide, article daté après le run qui ne masque pas une source muette
- [X] T026 [P] [US4] Dans `tests/test_etat.py`, écrire le test de `dernier_article` : mis à jour même par un run en échec, au contraire de `derniere_lecture` (FR-014)

### Implementation for User Story 4

- [X] T027 [US4] Dans `collecte.py`, reconnaître un flux illisible selon research.md (R3), mettre en erreur la seule source dont l'analyse lève une exception, et journaliser chaque source en erreur avec sa cause (FR-002)
- [X] T028 [US4] Dans `collecte.py`, calculer la date du dernier article et l'état de chaque source selon « État d'une source » de `data-model.md`, et compléter `Collecte.sources`
- [X] T029 [US4] Dans `cloturer` de `etat.py`, enregistrer `sources[].dernier_article` d'`etat.json`, selon « Clôture du run » de `data-model.md`

**Checkpoint**: chaque source en erreur figure dans le journal avec sa cause, et son état est exact.

---

## Phase 7: User Story 5 - Gérer la liste des sources (Priority: P2)

**Goal**: ajouter ou retirer une source en ne modifiant que `sources.opml`.

**Independent Test**: ajouter puis retirer une source, et vérifier l'effet au run suivant.

### Tests for User Story 5

- [X] T030 [P] [US5] Dans `tests/test_etat.py`, écrire les tests d'ajout et de retrait : une source ajoutée est collectée sur 72 heures, une source dont l'adresse change aussi, le suivi d'une source retirée disparaît, que le run soit en échec ou non
- [X] T031 [P] [US5] Dans `tests/test_collecte.py`, écrire les tests d'une source mal saisie : elle n'est pas lue, les autres le sont, elle est défaillante, journalisée avec sa cause, et son suivi reste inchangé après `cloturer` (FR-001, FR-012). Ne pas tester le vrai `sources.opml` : un test en échec arrêterait le run avant l'alerte ou le bulletin (spec 004, FR-003)

### Implementation for User Story 5

- [X] T032 [US5] Dans `collecter` de `collecte.py`, ne pas lire une source dont `Source.defaut` est rempli et la rendre défaillante dans `Collecte.sources` et la journaliser avec sa cause ; dans `cloturer` de `etat.py`, laisser son suivi inchangé et supprimer celui des sources absentes de `Collecte.sources` (« Clôture du run » de `data-model.md`)

**Checkpoint**: les cinq stories fonctionnent, seules et ensemble.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T033 Relire `collecte.py`, `etat.py` et `reglages.py` selon le principe VI de la constitution : retirer toute fonction, constante ou branche sans usage, et tout cas que les règles rendent impossible
- [X] T034 Exécuter quickstart.md : la suite, puis l'essai sur les flux réels, en vérifiant que `sources.opml` compte 41 sources, aucune mal saisie, sans arXiv ni AI News ; corriger tout écart avec les résultats attendus, ou les mettre à jour dans `specs/001-collecte-sources/quickstart.md` si une source a changé
- [X] T035 [P] Mettre à jour `README.md` : état du projet, commande des tests, essai de la collecte, ajout ou retrait d'une source
- [X] T036 [P] Mettre à jour `CHANGELOG.md`, et remplacer la section « Spec 001 — Collecte » de `docs/notes-plan.md` par un renvoi à `specs/001-collecte-sources/research.md`
- [ ] T037 Demander au propriétaire d'importer `sources.opml` dans NetNewsWire et de confirmer que les 41 sources apparaissent (US5, scénario 3)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup** : aucune dépendance.
- **Foundational** : après Setup ; bloque toutes les stories.
- **US1** : après Foundational.
- **US2** : après US1, dont elle complète `collecter`.
- **US3** : après US2, car un test de T022 utilise `cloturer` (T020).
- **US4** : après US2, dont elle complète `cloturer`.
- **US5** : après US4, car T032 utilise l'état des sources (T028), et T002.
- **Polish** : après toutes les stories.

Ordre conseillé : celui des phases. Presque tout le code tient dans `collecte.py`, donc mener plusieurs stories de front ferait
surtout naître des conflits.

### Within Each User Story

- Écrire les tests, les voir échouer, puis écrire le code.
- Lancer la suite complète à chaque checkpoint.

### Parallel Opportunities

- T002 et T003, dans deux fichiers indépendants.
- T016, dans `tests/test_etat.py`, avec T018, dans `tests/test_collecte.py`.
- T026 avec T024 ou T025 ; T030 avec T031 ; T035 avec T036.

## Parallel Example: User Story 2

```text
Tâche T016 : tests de charger et enregistrer, dans tests/test_etat.py
Tâche T018 : tests de reprise, dans tests/test_collecte.py
```

## Implementation Strategy

### MVP

Phases 1 à 3 : la collecte lit les vrais flux et choisit les articles. **S'arrêter et vérifier** avec `python collecte.py`.
Pour un usage réel, il faut aussi l'US2, de même priorité : sans elle, rien n'est mémorisé d'un run à l'autre.

### Incremental Delivery

1. Setup et Foundational : les sources se lisent.
2. US1 : les nouveautés sont choisies (MVP).
3. US2 : la mémoire et la reprise.
4. US3, US4, US5 : plafonds, santé des sources, gestion de la liste.
5. Polish : essai réel et documentation.

## Notes

- Aucun test n'accède à internet ; seuls T015 et T034 lisent les vrais flux.
- `data-model.md` fait foi pour les contraintes des champs ; les tâches y renvoient sans les recopier.
- L'enregistrement dans le dépôt et la planification relèvent de la spec 004.

## Phase 9: Convergence

- [X] T038 Dans `lire_sources` de `collecte.py`, lever `SourcesIllisibles`, avec le fichier et la cause, quand l'encodage déclaré est inconnu (`LookupError`) ou non géré (`ValueError`), et ajouter ces deux cas aux tests de fichier illisible de `tests/test_collecte.py` per FR-001 (partial)
