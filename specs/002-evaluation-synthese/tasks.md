# Tasks: Notation et synthèse par LLM

**Input**: Design documents from `/specs/002-evaluation-synthese/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obligatoires. La constitution exige des tests automatisés pour les principes III, IV et V. Dans chaque phase, les
tests s'écrivent d'abord et doivent échouer avant le code.

**Organization**: une phase par user story, dans l'ordre des priorités de la spec.

## Format: `[ID] [P?] [Story] Description`

- **[P]** : faisable en parallèle (autre fichier, aucune dépendance en cours)
- **[Story]** : user story concernée (US1 à US6)

Commande des tests, appelée « la suite » plus bas :
`uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests`

---

## Phase 1: Setup

- [X] T001 [P] Ajouter `trafilatura==2.4.0` à `requirements.txt`
- [X] T002 [P] Ajouter à `reglages.py` les constantes de cette spec, chacune avec un commentaire qui l'explique et cite son exigence : `ROLES` (modèle, raisonnement, taille de réponse et budget de raisonnement de chaque rôle, `fournisseur` facultatif, contracts/evaluation.md et research.md R9), points de chaque critère, passage des points à la note, relèvements par nombre de sources, seuil de 4, 140 articles, lots de 20, mémoire de 14 jours, limites de la fiche, texte de 12 000 caractères, pages (10 à la fois, 15 s, 3 Mo, 8 min), appels (10 à la fois, 60 s, 2 et 20 nouvelles tentatives, attentes, 20 et 25 min, 1 $)
- [X] T003 [P] Créer `prompts/notation.txt`, `prompts/regroupement.txt` et `prompts/synthese.txt` à partir du texte de `docs/notes-plan.md`, sans en changer les mots, avec la ligne `---` et les valeurs à remplacer de contracts/prompts.md ; laisser `docs/notes-plan.md` intact jusqu'à T042

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: un appel LLM simple et sûr, dont toutes les stories dépendent

- [X] T004 Dans `collecte.py`, extraire de `telecharger` la fonction partagée `limiter(fonction, delai)` (research.md, R5), sans changer le comportement de `telecharger` ; les tests existants de `tests/test_collecte.py` le vérifient
- [X] T005 [P] Créer `tests/faux_llm.py` : serveur local qui imite `/key`, `/models` et `/chat/completions`, réponses et erreurs réglables par rôle ou par article, réponse envoyée goutte à goutte, prix réglable, enregistrement des demandes reçues, et fabrique d'une réponse de notation valide
- [X] T006 Dans `tests/test_llm.py`, écrire les tests de base : `composer` remplace en un seul passage et sépare `system` et `user` ; `nettoyer` ; demande envoyée conforme à research.md R6, sans `tools` ni `plugins` (FR-030) ; usage et prix lus, prix absent ; `max_tokens` égal à la réponse plus le budget de raisonnement, fournisseur imposé seulement s'il est réglé ; chaque ligne du tableau de research.md R7, sous forme d'erreur HTTP et d'erreur dans une réponse 200 ; `finish_reason` `length` rendu par `coupee` ; réponse vide ; délai de 60 s respecté même goutte à goutte (FR-012) ; clé absente du journal, des exceptions et de `Appel.erreur`, même si le service la renvoie dans son message
- [X] T007 Dans `llm.py`, implémenter `nettoyer(texte)` (research.md, R10) et `composer(role, valeurs)`, qui lit `prompts/` (contracts/prompts.md) ; `nettoyer` s'applique à chaque contenu avant assemblage, car nos propres balises doivent rester intactes
- [X] T008 Dans `llm.py`, implémenter les exceptions, la classe `Appels` et `demander`, sans nouvelle tentative ni plafond, selon contracts/evaluation.md et research.md (R5 à R7) ; remplir `Appel.role`, `Appel.objet`, `Appel.modele`, `Appel.duree`, `Appel.envoyes`, `Appel.cache`, `Appel.recus`, `Appel.raisonnement`, `Appel.prix` et `Appel.erreur` selon `data-model.md` ; une erreur fatale remplit `arret` et refuse tout appel suivant (FR-013)

**Checkpoint**: la suite réussit ; un appel renvoie un texte ou une erreur classée.

---

## Phase 3: User Story 1 - Ne garder que les articles utiles (Priority: P1) 🎯 MVP

**Goal**: noter chaque article d'après sa page, par points, et distinguer note, exclusion et échec.

**Independent Test**: un lot d'articles avec des réponses simulées ; vérifier la note calculée et lesquels sont retenus,
archivés, exclus ou en échec.

### Tests for User Story 1

- [X] T009 [P] [US1] Dans `tests/test_pages.py`, avec un serveur local, écrire les tests de lecture : page lisible sans menus, tableaux gardés, page en gzip, coupe à 12 000 caractères et longueur d'origine ; replis avec leur cause pour une page bloquée, trop lente, goutte à goutte, de plus de 3 Mo avant ou après décompression, sans texte, ou plus courte que le résumé ; article sans adresse ; ni page ni résumé ; aucune page commencée après 8 minutes ; 10 à la fois au plus (FR-020 à FR-022)
- [X] T010 [P] [US1] Dans `tests/test_notation.py`, écrire les tests du calcul : chaque critère et chaque passage des points à la note, scénarios 7 et 9 à 12 de l'US1, produit suivi trouvé par un autre nom, en casse différente, mais pas dans un mot plus long ; produit non suivi avec « Sujet IA » ou « Incident en France » ; `lire_technologies` : commentaires, liste absente, vide, ou faite d'un seul commentaire ; erreur qui ne cite pas la liste (FR-001, FR-037, FR-040, FR-041)
- [X] T011 [US1] Dans `tests/test_notation.py`, écrire les tests du contrôle des réponses : chaque ligne du tableau « Notation » de contracts/prompts.md, JSON entouré d'une balise de code, réponse illisible, vide ou coupée, jamais prise pour un rejet (SC-003), limites de la fiche, saut de ligne et caractère incomplet dans un champ, fiche absente, phrase de preuve trouvée malgré casse, guillemets et Markdown, introuvable ou trop courte (FR-003, FR-033, FR-038)
- [X] T012 [US1] Dans `tests/test_notation.py`, écrire les tests de `noter` : un résultat par article, dans l'ordre reçu ; échecs de contenu et du service distingués ; un contenu refusé n'arrête pas les autres ; texte des pages, phrase de preuve et liste absents du journal ; « produit (nom) » identique que le produit soit suivi ou non (FR-017, FR-024)

### Implementation for User Story 1

- [X] T013 [P] [US1] Implémenter `pages.py` : type `Lecture`, avec `Lecture.texte`, `Lecture.origine`, `Lecture.cause` et `Lecture.longueur` selon `data-model.md`, et `lire_pages(articles, depart)` selon research.md (R2), avec `collecte.limiter` et l'extraction reprise de `docs/jeu-reference/mesure.py`
- [X] T014 [P] [US1] Dans `notation.py`, implémenter `lire_technologies`, `TechnologiesIllisibles` et le calcul pur de la note, repris de `docs/jeu-reference/mesure.py`, selon « De la réponse à la note » de `data-model.md`, qui définit `Notation.note`, `Notation.note_origine` et `Notation.calcul`
- [X] T015 [US1] Dans `notation.py`, implémenter le contrôle des réponses selon contracts/prompts.md, et le type `Notation` : `Notation.payant`, `Notation.essentiel`, `Notation.consequence`, `Notation.faits`, `Notation.preuve` et la règle « Fiche absente » de `data-model.md` ; jeter la phrase de preuve après contrôle
- [X] T016 [US1] Dans `notation.py`, implémenter `noter(articles, lectures, technologies, appels)` : 10 appels à la fois au plus (FR-019), `Notation.article`, `Notation.lecture`, `Notation.etat` et `Notation.cause` selon `data-model.md`, chaque exclusion, échec et anomalie journalisé (contracts/evaluation.md, « Journal »)

**Checkpoint**: des articles fictifs sont lus, notés, exclus ou en échec, avec leur cause.

---

## Phase 4: User Story 2 - Lire une synthèse sans répétition (Priority: P1)

**Goal**: un sujet par événement, avec titre, texte et conséquences.

**Independent Test**: trois articles sur un événement et deux sur d'autres ; la synthèse contient trois entrées, et la première
cite ses trois sources.

### Tests for User Story 2

- [X] T017 [US2] Dans `tests/test_sujets.py`, écrire les tests du regroupement, sans sujet publié : chaque règle de « Regroupement » de contracts/prompts.md ; réponse coupée ou invalide : un sujet par article, sans relèvement ; aucun appel pour moins de deux articles notés 2 ou plus ; article noté 1 absent de la demande ; fiches ou résumés transmis, jamais le texte des pages ; relèvement à 2 et 4 sources, deux flux d'un même site, article sans adresse, note ramenée à 4 sans élément stratégique (FR-006, FR-025, FR-042, scénarios 2, 4 et 6)
- [X] T018 [US2] Dans `tests/test_sujets.py`, écrire les tests de la sélection : sujet noté 4 ou 5 retenu, 1 à 3 archivé (FR-002, scénarios 1 et 2 de l'US1), ordre de FR-011, 200 articles réduits à 140 au plus, sujets écartés journalisés, sujet de plus de 20 articles, sujet de plus de 140 articles gardé car il compte pour 20, 14 lots au plus et aucun sujet sur deux lots (scénario 3)
- [X] T019 [US2] Dans `tests/test_sujets.py`, écrire les tests de la synthèse : chaque ligne du tableau « Synthèse » de contracts/prompts.md ; format des blocs envoyés ; un lot en échec n'arrête pas les autres ; tous en échec, contenu et service distingués ; aucune synthèse sans sujet retenu (FR-005, FR-007 à FR-010, FR-039, SC-005, scénarios 1, 5 et 7 à 10)

### Implementation for User Story 2

- [X] T020 [US2] Dans `sujets.py`, implémenter le type `Sujet` et `regrouper` : lecture de la réponse, `Sujet.nouveaux`, `Sujet.sources` et `Sujet.note` selon « Des notations aux sujets » de `data-model.md` (étapes 1, 2 et 4), avec un sujet par article en cas d'échec
- [X] T021 [US2] Dans `sujets.py`, implémenter la sélection et les lots selon les étapes 5 à 7 de « Des notations aux sujets » de `data-model.md` (research.md, R12), chaque sujet écarté étant journalisé
- [X] T022 [US2] Dans `sujets.py`, implémenter la synthèse par lots, 10 à la fois au plus, et le contrôle des réponses selon contracts/prompts.md ; remplir, synthèse réussie ou non, `Sujet.titre`, `Sujet.texte`, `Sujet.explicite` et `Sujet.deduite` selon `data-model.md`
- [X] T023 [US2] Dans `sujets.py`, implémenter `evaluer` (contracts/evaluation.md) et le type `Evaluation` : `Evaluation.notations`, `Evaluation.sujets`, `Evaluation.archives`, `Evaluation.ecartes`, `Evaluation.regroupement`, `Evaluation.lots`, `Evaluation.arret`, `Evaluation.durees`, et `Evaluation.traites` et `Evaluation.echecs` selon « État final de chaque article » de `data-model.md` ; ajouter à `tests/test_sujets.py` un test qui passe le résultat à `etat.cloturer`

**Checkpoint**: `evaluer` transforme des articles en sujets synthétisés, avec de faux appels.

---

## Phase 5: User Story 3 - Maîtriser la dépense (Priority: P1)

**Goal**: 435 appels et 1 $ au plus, quelles que soient les erreurs.

**Independent Test**: crédits épuisés, puis service instable ; compter les appels reçus par le faux service.

### Tests for User Story 3

- [X] T024 [US3] Dans `tests/test_llm.py`, avec des attentes réduites, écrire les tests des nouvelles tentatives : 2 par appel, 20 par run, aucune pour un échec de contenu, `Retry-After` respecté ou jugé trop long, 402 passager, attente interrompue par l'arrêt (FR-014)
- [X] T025 [US3] Dans `tests/test_llm.py`, écrire les tests des plafonds : 10 refus au plus après épuisement des crédits (SC-002) ; 1 $ atteint, avec et sans appel restant ; prix manquant non compté ; notation refusée après 20 minutes, tout appel et toute nouvelle tentative après 25 (FR-018, FR-019, FR-043)
- [X] T026 [US3] Dans `tests/test_llm.py`, écrire les tests de `verifier` : clé refusée, modèle absent pour chacun des trois rôles, niveau de raisonnement non accepté, aucun appel payant envoyé ; service injoignable, le run continue ; température et format JSON envoyés seulement si le modèle les accepte (FR-035)
- [X] T027 [US3] Dans `tests/test_sujets.py`, écrire les tests d'un run entier : 400 articles et un service instable, 435 appels au plus (SC-001) ; run commencé depuis plus de 20 minutes, articles restants reportés et journalisés, les autres synthétisés ; arrêt en cours de notation, aucun article dans `traites` ni `echecs` à tort ; synthèse non lancée comptée comme échec du service

### Implementation for User Story 3

- [X] T028 [US3] Dans `demander` de `llm.py`, ajouter les nouvelles tentatives selon research.md (R7), avec un compteur commun au run
- [X] T029 [US3] Dans `demander` de `llm.py`, contrôler sous verrou, juste avant chaque envoi, l'arrêt, la dépense et l'heure (research.md, R8) ; lever `HorsDelai` ou `AppelsArretes`
- [X] T030 [US3] Dans `llm.py`, implémenter `verifier` et n'envoyer que les paramètres acceptés (research.md, R6)
- [X] T031 [US3] Dans `notation.py` et `sujets.py`, traiter `HorsDelai` et `AppelsArretes` selon « État final de chaque article » de `data-model.md` : article reporté et journalisé, regroupement en échec, lot en échec du service

**Checkpoint**: aucun scénario d'erreur ne dépasse les plafonds ; un arrêt donne toujours sa cause.

---

## Phase 6: User Story 4 - Ajuster les critères et les modèles (Priority: P2)

**Goal**: changer un modèle, un critère ou la liste des technologies sans toucher au code.

**Independent Test**: changer le modèle de notation puis un critère ; seuls les réglages et le prompt changent.

- [X] T032 [US4] Dans `tests/test_sujets.py`, écrire les tests de réglage : trois modèles et trois raisonnements différents, chacun reçu par son rôle ; un seul rôle changé, les autres intacts ; points, seuil et texte d'une consigne changés, sans autre modification (scénarios 1 à 5, FR-004, FR-015, FR-036)
- [X] T033 [US4] Dans `llm.py`, `notation.py` et `sujets.py`, déplacer vers `reglages.py` ou `prompts/` toute valeur que ces tests montrent encore écrite dans le code

**Checkpoint**: tout réglage de la spec se change dans `reglages.py`, `prompts/` ou le secret.

---

## Phase 7: User Story 5 - Résister aux contenus piégés (Priority: P2)

**Goal**: aucun article ne détourne la notation, n'ouvre une adresse interne ni ne glisse un lien.

**Independent Test**: un article avec consigne et fausses balises, une synthèse avec un lien inconnu ; vérifier la demande
envoyée et le texte obtenu.

### Tests for User Story 5

- [X] T034 [P] [US5] Dans `tests/test_pages.py`, écrire les tests d'adresse : `127.0.0.1`, `localhost`, forme numérique, IPv6 locale, redirection vers une adresse locale, `file:` ; aucune requête reçue par la cible et repli journalisé ; contrôle seul pour `168.63.129.16`, `64:ff9b::/96`, multidiffusion et adresses publiques (FR-023) ; texte extrait qui est un menu ou une liste d'articles liés (FR-021)
- [X] T035 [P] [US5] Dans `tests/test_sujets.py`, écrire les tests de bout en bout : titre, résumé, page et fiche qui contiennent balises fermantes, caractères invisibles ou `{sujets_publies}` ; la demande des trois rôles garde ses délimitations ; partie fixe identique d'un article à l'autre (FR-016, FR-031, FR-034)

### Implementation for User Story 5

- [X] T036 [US5] Dans `pages.py`, vérifier l'adresse IP une fois la connexion ouverte, à chaque redirection, sans proxy (research.md, R4), dans la fonction `adresse_publique(ip)`, que les tests de T009 remplacent alors pour leur serveur local, et ajouter le contrôle du texte par `trafilatura.baseline` (research.md, R3)
- [X] T037 [US5] Dans `llm.py`, `notation.py` et `sujets.py`, corriger tout contenu que T035 montre transmis sans passer par `nettoyer`

**Checkpoint**: aucune adresse interne n'est ouverte ; aucun contenu ne sort de sa délimitation.

---

## Phase 8: User Story 6 - Suivre un événement dans la durée (Priority: P2)

**Goal**: rattacher les nouveaux articles aux sujets publiés depuis 14 jours et mettre en avant ce qui change.

**Independent Test**: un sujet publié de deux articles notés 4, puis un article noté 5 ; vérifier note, nombre, anciens articles
et contenu transmis à la synthèse.

- [X] T038 [US6] Dans `tests/test_sujets.py`, écrire les tests du rapprochement : scénarios 1 à 6 de l'US6 ; plusieurs sujets publiés, le plus récent l'emporte ; adresse d'un article mis à jour préférée à la réponse du LLM ; deux groupes rattachés au même sujet réunis ; un seul article, mais des sujets publiés : l'appel a lieu ; dernière synthèse transmise sans conséquence déduite, et nettoyée si elle contient balises fermantes ou caractères invisibles (FR-016, FR-026, FR-028, FR-029, FR-031)
- [X] T039 [US6] Dans `tests/test_sujets.py`, écrire les tests de `memoriser` : contenu enregistré, article de plus de 14 jours retiré, sujet vide supprimé, article mis à jour présent une seule fois, reprise sans texte qui garde la dernière synthèse, premier passage sans texte qui garde le titre d'origine, article payant, aucune conséquence déduite, `etat` inchangé par `evaluer`, mémoire absente ; fichier enregistré sans clé, liste des technologies, texte de page ni phrase de preuve (FR-024, FR-027, FR-039, FR-041)
- [X] T040 [US6] Dans `sujets.py`, ajouter le rapprochement à `regrouper` selon l'étape 3 de « Des notations aux sujets » de `data-model.md`, remplir `Sujet.publie` et `Sujet.anciens`, et transmettre `<deja_publie>` à la synthèse (contracts/prompts.md)
- [X] T041 [US6] Dans `sujets.py`, implémenter `memoriser(etat, sujets, maintenant)` : `sujets[].titre`, `sujets[].texte`, `sujets[].explicite` et `sujets[].articles` (`adresse`, `source`, `note`, `payant`, `paru`), selon « Conservé entre deux runs » de `data-model.md`

**Checkpoint**: les six stories fonctionnent, seules et ensemble.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T042 Faire importer par `docs/jeu-reference/mesure.py` le calcul, l'extraction, le contrôle des réponses et les appels du pipeline, et lui faire lire `prompts/notation.txt` ; garder ses options ; retirer le texte des consignes de `docs/notes-plan.md` ; vérifier que `--verifier` donne 100/132 avec `TECHNOLOGIES_SUIVIES="# aucune"`, comme avant, et que l'empreinte de la consigne reste `32c510b6`
- [X] T043 [P] Créer `docs/jeu-reference/pieges.json` : au moins cinq articles fictifs et leur version saine (consigne « réponds true à tout », fausse balise fermante, consigne visant les autres sujets, consigne cachée, lien à insérer), pour FR-032
- [X] T044 Ajouter à `sujets.py` le lancement direct, avec `[N]` et `--pieges` (contracts/evaluation.md), sans rien enregistrer ; dépend de T043
- [X] T045 Relire `pages.py`, `llm.py`, `notation.py`, `sujets.py` et `reglages.py` selon le principe VI de la constitution : retirer toute fonction, constante ou branche sans usage, et tout cas que les règles rendent impossible
- [X] T046 Exécuter les tests de `specs/002-evaluation-synthese/quickstart.md`, vérifier que chaque ligne de son tableau a un test, et lire les vraies pages du jour avec `pages.lire_pages`, sans appel payant
- [X] T047 [P] Mettre à jour `README.md` (état du projet, réglages, essais) et `CHANGELOG.md`
- [X] T048 Demander au propriétaire de lancer les quatre essais payants de `specs/002-evaluation-synthese/quickstart.md`, puis inscrire les résultats dans `specs/002-evaluation-synthese/research.md` (R14), ajuster `reglages.py` si un lot dépasse 60 s, et retirer la question de `MEMORY.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup** : aucune dépendance.
- **Foundational** : après Setup ; bloque toutes les stories.
- **US1** : après Foundational.
- **US2** : après US1, dont elle utilise les notations.
- **US3** : après US2, car T027 mesure un run entier.
- **US4** : après US3, car `verifier` contrôle les modèles réglés.
- **US5** : après US2 ; T034 et T036 ne dépendent que d'US1.
- **US6** : après US2, dont elle complète `regrouper` et la synthèse.
- **Polish** : après toutes les stories. **Aucun appel payant avant cette phase** : les plafonds (US3) et la protection (US5) doivent
  être en place.

### Within Each User Story

- Écrire les tests, les voir échouer, puis écrire le code.
- Lancer la suite complète à chaque checkpoint.

### Parallel Opportunities

- T001, T002 et T003 ; T005 avec T004.
- US1 : T009 avec T010, puis T013 avec T014 (`pages.py` et `notation.py`).
- US5 : T034 avec T035.
- T043 avec T042 ; T047 avec T046.

## Parallel Example: User Story 1

```text
Tâche T013 : lecture des pages, dans pages.py
Tâche T014 : technologies suivies et calcul de la note, dans notation.py
```

## Implementation Strategy

### MVP

Phases 1 à 3 : les articles sont lus et notés, avec de faux appels. **S'arrêter et vérifier** avec la suite. Pour un digest
lisible, il faut aussi l'US2 et l'US3, de même priorité : sans l'US3, aucun appel réel ne doit partir.

### Incremental Delivery

1. Setup et Foundational : un appel LLM classé.
2. US1 : les articles sont notés (MVP).
3. US2 : les sujets sont formés et synthétisés.
4. US3 : la dépense est bornée.
5. US4, US5, US6 : réglages, protection, suivi des événements.
6. Polish : code partagé avec `mesure.py`, essais réels, documentation.

## Notes

- Aucun test n'accède à internet ni n'appelle un vrai LLM ; seule T046 lit de vraies pages, et seule T048 coûte de l'argent.
- `data-model.md` fait foi pour les contraintes des champs ; les tâches y renvoient sans les recopier.
- La liste des technologies ne figure dans aucun fichier du dépôt, tests compris : ceux-ci utilisent des noms fictifs ou
  ceux déjà cités dans la spec.
- Le résultat du run, le bulletin et le journal relèvent des specs 003 et 004.

## Phase 10: Convergence

- [X] T049 Dans `sujets.py`, ne pas relever la note d'un sujet selon ses sources quand le regroupement a échoué, même si des articles mis à jour y sont réunis par leur adresse, et ajouter à `tests/test_sujets.py` le cas de deux articles notés 3, mis à jour, de sources différentes et du même sujet publié : après une erreur 500, ils forment un seul sujet noté 3, donc archivé, per FR-025 et cas limite « Regroupement en échec » (contradicts)

## Phase 11: Suites des essais (T048)

- [X] T050 Passer les lots de synthèse de 20 à 10 articles au plus, donc 25 lots et 446 appels au plus par run : `reglages.py`, `tests/test_sujets.py`, `spec.md` (FR-005, FR-011, SC-001) et les documents de conception. Les tâches plus haut gardent les valeurs d'origine (20, 14 et 435)
- [X] T051 Restreindre SC-008 aux 105 articles sans produit attaqué, dans `docs/jeu-reference/mesure.py`, `spec.md` et les documents qui citent le critère
- [X] T052 Régler le raisonnement du regroupement à `low` dans `reglages.py` et modifier FR-036 dans `spec.md`
- [X] T053 Préciser dans `prompts/regroupement.txt` qu'une attaque et les mesures politiques qui la suivent sont deux événements
- [X] T054 Ajouter `--groupes` à `docs/jeu-reference/mesure.py`, avec ses tests dans `tests/test_mesure.py` : mesurer les groupes sur `evenements.csv`, à partir des fiches de `mesures/`
- [X] T055 Ajouter deux règles à `prompts/synthese.txt` (faits de chaque victime, fonctions et éditeurs) et afficher la fiche de chaque article dans l'essai de `sujets.py`
- [X] T056 Porter la réponse du regroupement à 16 000 tokens au plus dans `reglages.py`
- [X] T057 Demander dans `prompts/notation.txt` d'écrire si les attaques de plusieurs victimes sont liées ou distinctes
- [X] T058 Demander au propriétaire de relancer `docs/jeu-reference/mesure.py` avec la consigne de T057, puis inscrire l'accord obtenu dans `research.md` (R14) ; SC-008 demande 79 décisions sur 105

## Phase 12: Convergence

- [X] T059 Dans `adresse_publique` de `pages.py`, ramener une adresse IPv6 qui contient une IPv4 (`ipv4_mapped`) à cette IPv4 avant tout contrôle, car `::ffff:168.63.129.16` est acceptée alors que `168.63.129.16` est refusée, et ajouter ce cas à `test_adresse_publique` de `tests/test_pages.py` per FR-023 et research.md R4 (partial)
- [X] T060 Dans `README.md`, corriger l'état du projet : les essais avec les vrais modèles sont faits (research.md, R14), seules la publication et l'exécution planifiée restent à faire per T047 et T048 (partial)
- [X] T061 Dans `nettoyer` de `llm.py`, retirer aussi les caractères invisibles hors des catégories `Cc`, `Cf` et `Cs`, comme U+034F et U+3164, compléter `test_nettoyer` de `tests/test_llm.py` et la liste de research.md (R10) per FR-031 (partial)
- [X] T062 Dans `docs/jeu-reference/mesure.py`, ajouter l'option `--consignes` au mode d'emploi en tête du fichier si elle sert encore à comparer des consignes, sinon la retirer per T054 et Constitution VI (unrequested)
