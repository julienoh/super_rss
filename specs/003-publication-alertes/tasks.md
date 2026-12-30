# Tasks: Publication du digest et alertes

**Input**: Design documents from `/specs/003-publication-alertes/`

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

- [X] T001 [P] Ajouter à `reglages.py` les constantes de cette spec, chacune avec un commentaire qui l'explique et cite son exigence : adresse du site et nom du flux (research.md, R7), heure de début d'une journée (6 h, spec 004 FR-016), 2 journées avant l'alerte de silence (FR-025), 30 jours de conservation des runs, 5 runs cités dans l'alerte de silence
- [X] T002 [P] Déplacer de `tests/test_sujets.py` vers `tests/faux_llm.py` les fabriques `noter` et `publie`, sans changer leur comportement, pour les partager avec les tests de cette spec ; la suite doit encore réussir

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: le type commun à toutes les stories

- [X] T003 Créer `resultat.py` avec les cinq valeurs, le type `Resultat` (`Resultat.valeur`, `Resultat.cause` et `Resultat.detail` selon `data-model.md`) et la table qui associe à chaque cause d'échec son action attendue (« Causes d'échec » de `data-model.md`)

**Checkpoint**: un résultat peut être fabriqué à la main dans les tests des stories suivantes.

---

## Phase 3: User Story 1 - Lire le digest dans son lecteur RSS (Priority: P1) 🎯 MVP

**Goal**: un bulletin par run productif, dans un flux valide, à une adresse stable.

**Independent Test**: publier un bulletin à partir de sujets de test et relire le flux avec `feedparser`, puis l'ouvrir dans un
lecteur RSS.

### Tests for User Story 1

- [X] T004 [US1] Dans `tests/test_publication.py`, écrire les tests d'une entrée : HTML exact de contracts/flux.md pour un sujet d'un seul article, avec résumé et conséquences ; libellés ajoutés par le code ; aucune ligne pour une conséquence absente ; sujet sans texte réduit à son titre et à ses liens ; ni liste, ni retour à la ligne, ni retrait ; aucun calcul de note (FR-005, FR-015, FR-017, FR-018, FR-020, FR-026, scénarios 4 à 6)
- [X] T005 [US1] Dans `tests/test_publication.py`, écrire les tests de neutralisation : balises, guillemets et esperluettes dans le titre, le texte, les conséquences, la source et l'adresse ; adresse `javascript:` ou vide rendue inactive, avec le nom de la source conservé (FR-004, scénario 3)
- [X] T006 [US1] Dans `tests/test_publication.py`, écrire les tests du flux, relu par `feedparser` et par `xml.etree` : flux vide, puis avec un bulletin ; canal, titre, `guid` et `pubDate` de contracts/flux.md ; HTML retrouvé à l'identique ; caractère de contrôle, U+FFFE, U+FFFF et caractère incomplet retirés ; écriture interrompue qui laisse l'ancien fichier intact (FR-001, FR-002, SC-005)
- [X] T007 [US1] Dans `tests/test_publication.py`, écrire les tests de l'état : bulletin remplacé par un run « publié » ou « dégradé », conservé à l'identique par « rien de nouveau », « rien de pertinent » et « échec » (FR-003, FR-009, scénarios 1 et 2)

### Implementation for User Story 1

- [X] T008 [US1] Dans `publication.py`, implémenter le texte neutralisé (`llm.ligne` puis `html.escape`), le lien actif seulement en `http` ou `https`, l'adresse rendue inactive étant journalisée, et l'entrée d'un sujet selon contracts/flux.md
- [X] T009 [US1] Dans `publication.py`, implémenter `composer_bulletin(sujets, resultat, collecte, maintenant, journal=None)` (contracts/publication.md) avec ses entrées, sans pied ni liens des journaux, ajoutés en T026
- [X] T010 [US1] Dans `publication.py`, implémenter `suivre(etat, resultat, maintenant, bulletin="", lien="")` pour `bulletin.date`, `bulletin.html`, `runs[].date` et `runs[].resultat` selon « Conservé entre deux runs » et « Effet d'un run sur l'état » de `data-model.md`, runs de plus de 30 jours retirés
- [X] T011 [US1] Dans `publication.py`, implémenter `ecrire_flux(etat, chemin, maintenant)` avec `xml.etree` : canal et bulletin de contracts/flux.md, caractères interdits en XML retirés à un seul endroit (research.md, R1), fichier temporaire puis `os.replace` comme dans `etat.enregistrer`, dossier créé s'il manque

**Checkpoint**: un bulletin de test est publié et relu sans erreur.

---

## Phase 4: User Story 2 - Être prévenu d'une panne (Priority: P1)

**Goal**: une seule alerte par panne, et une alerte après deux journées sans bulletin.

**Independent Test**: trois runs en échec puis un succès ; vérifier les alertes, le bulletin conservé et la fin de panne.

### Tests for User Story 2

- [X] T012 [US2] Dans `tests/test_publication.py`, écrire les tests de la panne : trois échecs puis une reprise, avec une seule alerte placée avant le bulletin, même `guid` et même `pubDate`, bulletin inchangé, nombre de runs, reprise journalisée ; cause qui change : la première en titre, la dernière et son action dans le corps ; détail échappé et absent du titre ; lien du run et lien vers tous les journaux ; panne avant tout bulletin (FR-012 à FR-014, SC-001, SC-002, scénarios 1 à 3)
- [X] T013 [US2] Dans `tests/test_publication.py`, écrire les tests du silence : rien après 1 journée, alerte après 2, même `guid` et nombre mis à jour ensuite, retrait au bulletin ; journée de 6 h à 6 h, y compris un run à 3 h ; journée sans run comptée ; second run le même jour sans effet ; échec qui interrompt le décompte ; décompte depuis le premier run si aucun bulletin n'a paru ; texte de contracts/flux.md ; jamais deux alertes à la fois ; `pubDate` jamais dans le futur (FR-025, scénario 4)

### Implementation for User Story 2

- [X] T014 [US2] Dans `suivre` de `publication.py`, tenir à jour `panne.debut`, `panne.cause`, `panne.derniere_cause`, `panne.detail`, `panne.runs` et `panne.lien` selon « Conservé entre deux runs » et « Effet d'un run sur l'état » de `data-model.md`, et journaliser le début et la fin d'une panne, avec sa durée
- [X] T015 [US2] Dans `publication.py`, implémenter la journée de 6 h à 6 h, avec `collecte.jour`, et le nombre de journées sans bulletin, déduit de l'état sans compteur (research.md, R6)
- [X] T016 [US2] Dans `ecrire_flux` de `publication.py`, ajouter en premier l'alerte de panne ou de silence, selon « Éléments » et « Alertes » de contracts/flux.md

**Checkpoint**: une panne ou un silence se voit dans le flux, une seule fois.

---

## Phase 5: User Story 3 - Distinguer une journée calme d'un problème (Priority: P1)

**Goal**: un résultat explicite pour chaque run.

**Independent Test**: produire chacun des cinq résultats avec des bilans de run simulés.

### Tests for User Story 3

- [X] T017 [P] [US3] Dans `tests/test_resultat.py`, écrire les tests des échecs : chaque ligne de « Causes d'échec » de `data-model.md` et leur ordre ; 30 échecs sur 50, exactement la moitié, exclus comptés comme réussis, reportés ignorés, aucun article noté ; un seul lot refusé pour son contenu ou en panne de service ; toutes les sources en erreur, ou 30 sur 42 sans article retenu ; `interrompu` pour chaque exception attendue, puis pour une erreur imprévue, sans détail (FR-008, scénarios 3, 4 et 6)
- [X] T018 [US3] Dans `tests/test_resultat.py`, écrire les tests des quatre autres résultats selon « Autres résultats » de `data-model.md` : chaque motif de « dégradé » et son détail, 2 échecs sur 50, 30 sources en erreur sur 42 avec un bulletin ; report dû à un plafond qui ne dégrade pas ; « rien de pertinent » avec ses échecs et ses reports ; « rien de nouveau » (FR-007, FR-010, scénarios 1, 2 et 5)

### Implementation for User Story 3

- [X] T019 [US3] Dans `resultat.py`, implémenter `interrompu(erreur)` pour `TechnologiesIllisibles`, `SourcesIllisibles`, `AppelsArretes` et toute autre exception (research.md, R4)
- [X] T020 [US3] Dans `resultat.py`, implémenter `determiner(collecte, evaluation)`, fonction pure, selon « Causes d'échec » et « Autres résultats » de `data-model.md`

**Checkpoint**: chaque bilan de run donne un seul résultat, avec sa cause.

---

## Phase 6: User Story 4 - Repérer l'essentiel d'un coup d'œil (Priority: P2)

**Goal**: les entrées dans le bon ordre, avec leur note, leur nombre d'articles et leurs sources.

**Independent Test**: cinq sujets de notes et de tailles différentes, dont un sans texte ; vérifier l'ordre, la présence des cinq
et l'absence de tout calcul de note.

### Tests for User Story 4

- [X] T021 [US4] Dans `tests/test_publication.py`, écrire les tests de l'ordre : élément stratégique, jour à l'heure de Paris, note, puis nombre d'articles, anciens compris ; sujet sans article daté classé au jour du bulletin ; tous les sujets et tous leurs articles présents, même sans texte (FR-017, FR-022, SC-004, scénarios 1, 2, 5 et 8)
- [X] T022 [US4] Dans `tests/test_publication.py`, écrire les tests des nombres et des liens : « (3) », « (3*) » et aucun nombre pour un seul article ; notes devant les sources par ordre décroissant, note du sujet différente de celle de ses articles ; ligne « Déjà paru » du plus récent au plus ancien, avec les dates ; un nouvel article et un ancien ; « (payant) » pour un nouvel article et pour un ancien (FR-016, FR-019, FR-021, FR-023, FR-027, scénarios 3, 4, 6, 7, 9 et 10)

### Implementation for User Story 4

- [X] T023 [US4] Dans `composer_bulletin` de `publication.py`, trier les sujets selon « Contenu d'une entrée » de `data-model.md`, sans modifier la liste reçue
- [X] T024 [US4] Dans l'entrée d'un sujet de `publication.py`, ajouter le nombre d'articles, l'étoile, les notes des articles, la ligne « Déjà paru » et la mention « (payant) », selon « Contenu d'une entrée » de `data-model.md` et contracts/flux.md

**Checkpoint**: le bulletin se lit dans l'ordre voulu.

---

## Phase 7: User Story 5 - Repérer les anomalies sans ouvrir les journaux (Priority: P3)

**Goal**: un pied qui signale ce qui demande une action, et rien d'autre.

**Independent Test**: un bulletin avec une source défaillante et un échec partiel, puis un autre sans anomalie.

- [X] T025 [US5] Dans `tests/test_publication.py`, écrire les tests de la fin du bulletin : sources défaillantes, muettes et mal saisies avec leur état et leur cause échappée ; source en erreur depuis moins de 3 jours absente, sauf au-delà de la moitié des sources, où toutes figurent ; détail d'un run dégradé ; aucun pied sans anomalie ; liens des journaux avec et sans journal du run, toujours en dernier (FR-006, FR-024, scénarios 1 à 3)
- [X] T026 [US5] Dans `composer_bulletin` de `publication.py`, ajouter le pied et les liens des journaux selon contracts/flux.md

**Checkpoint**: les cinq stories fonctionnent, seules et ensemble.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T027 Dans `tests/test_publication.py`, ajouter un test de bout en bout avec les faux appels de `tests/faux_llm.py` : évaluation, résultat, bulletin, `sujets.memoriser`, `suivre`, `etat.cloturer`, flux et `etat.enregistrer` dans l'ordre de contracts/publication.md, puis un second run dont un sujet revient avec « (2*) » et « Déjà paru » ; ni la clé, ni la liste des technologies dans le flux ou l'état
- [X] T028 [P] Créer `tests/exemple_flux.py`, qui écrit dans le dossier reçu un flux fictif avec une alerte et chaque type d'entrée (quickstart.md)
- [X] T029 Relire `resultat.py`, `publication.py` et `reglages.py` selon le principe VI de la constitution : retirer toute fonction, constante ou branche sans usage, et tout cas que les règles rendent impossible
- [X] T030 Exécuter la suite et vérifier que chaque ligne du tableau de `specs/003-publication-alertes/quickstart.md` a un test
- [X] T031 [P] Mettre à jour `README.md` (état du projet, adresse du flux) et `CHANGELOG.md`
- [X] T032 Demander au propriétaire l'essai dans NetNewsWire et le passage au validateur RSS de `specs/003-publication-alertes/quickstart.md`, puis inscrire les résultats dans `specs/003-publication-alertes/research.md` (R1 et R2) et corriger le HTML si besoin

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup** : aucune dépendance.
- **Foundational** : après Setup ; bloque toutes les stories.
- **US1** : après Foundational.
- **US2** : après US1, dont elle complète `suivre` et `ecrire_flux`.
- **US3** : après Foundational ; indépendante des autres, dans un autre fichier.
- **US4** : après US1, dont elle complète les entrées.
- **US5** : après US1 ; ses tests fabriquent leur `Resultat`, sans attendre US3.
- **Polish** : après toutes les stories.

### Within Each User Story

- Écrire les tests, les voir échouer, puis écrire le code.
- Lancer la suite complète à chaque checkpoint.

### Parallel Opportunities

- T001 et T002.
- US3 en entier (`resultat.py`) avec US1, US2, US4 ou US5 (`publication.py`). Ces quatre dernières partagent les mêmes fichiers et
  se suivent.
- T028 avec T027 ; T031 avec T030.

## Parallel Example: User Stories 1 et 3

```text
Tâches T004 à T011 : bulletin et flux, dans publication.py
Tâches T017 à T020 : résultat du run, dans resultat.py
```

## Implementation Strategy

### MVP

Phases 1 à 3 : un bulletin de test est publié dans un flux valide. **S'arrêter et vérifier** avec la suite. Avant tout run réel, il
faut aussi l'US2 et l'US3, de même priorité : sans elles, une panne resterait silencieuse.

### Incremental Delivery

1. Setup et Foundational : le type `Resultat`.
2. US1 : un bulletin lisible (MVP).
3. US2 : les alertes.
4. US3 : les cinq résultats.
5. US4 et US5 : ordre, nombres, « Déjà paru » et pied.
6. Polish : bout en bout, essai dans le lecteur, documentation.

## Notes

- Aucun test n'accède à internet ni ne coûte d'argent ; seule T032 demande une action du propriétaire.
- `data-model.md` et `contracts/` font foi ; les tâches y renvoient sans les recopier.
- Planification, journaux, commit et mise en ligne relèvent de la spec 004, comme l'affichage d'un run en échec par l'outil
  d'exécution (FR-011) : cette spec fournit seulement le résultat.

## Phase 9: Convergence

- [X] T033 Dans `former` de `sujets.py`, ne plus prendre l'adresse de l'article comme titre d'un sujet dont l'article n'a pas de titre, mais un titre sans adresse, par exemple « Article de Next.ink » ; écrire d'abord dans `tests/test_publication.py` le test d'un tel sujet resté sans texte, dont l'entrée ne montre l'adresse que dans son lien, per FR-020, FR-017 (contradicts)

## Phase 10: Revue de code

- [X] T034 Dans `publication.py`, annoncer dans l'alerte de silence les jours écoulés depuis le dernier bulletin, même après un échec (FR-025)
- [X] T035 Dans `resultat.py`, mentionner un regroupement en échec dans le détail de « rien de pertinent » (FR-010)
- [X] T036 Dans `lire_sources` de `collecte.py`, ne citer que le nom du fichier de sources, car le message paraît dans le flux public (FR-013)
