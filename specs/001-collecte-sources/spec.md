# Feature Specification: Collecte des sources et reprise

**Feature Branch**: `001-collecte-sources`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Collecter les articles nouveaux des flux suivis, reprendre automatiquement ceux qui n'ont pas
abouti grâce à une fenêtre de 72 heures, plafonner le volume et surveiller l'état des sources.

## Clarifications

### Session 2026-12-22

- Q: Quand une seule source tombe en panne plus de 3 jours, faut-il récupérer à son retour les articles publiés entre-temps ? → A: Oui, remonter pour chaque source à sa dernière lecture réussie si elle date de plus de 72 heures.
- Q: Que faire des deux flux arXiv, qui publient environ 1 500 articles différents par jour à la même heure ? → A: Les retirer de la liste de départ.
- Q: Au bout de combien de temps une source qui ne répond plus doit-elle être signalée ? → A: Après 3 jours sans lecture réussie ; immédiatement si elle n'a jamais pu être lue.

### Session 2026-12-25

- Q: Deux adresses qui ne diffèrent que par des paramètres de suivi, un fragment ou http au lieu de https désignent-elles le même article ? → A: Oui : l'identité repose sur l'adresse normalisée (sans paramètres de suivi ni fragment, http traité comme https, hôte en minuscules) ; le lien publié reste l'original.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recevoir chaque nouveauté une seule fois (Priority: P1)

Le lecteur suit plusieurs dizaines de sources sans les parcourir et ne revoit pas un article déjà
traité.

**Why this priority**: sans collecte fiable, aucune autre fonction n'a de matière.

**Independent Test**: lancer deux collectes sur les mêmes flux de test, en considérant les articles de
la première comme traités, et vérifier que la seconde ne renvoie que les ajouts.

**Acceptance Scenarios**:

1. **Given** des flux contenant des articles récents, **When** la collecte s'exécute, **Then** tous les
   articles non traités de la fenêtre sont transmis à la notation, avec leur source.
2. **Given** un article déjà traité et encore présent dans son flux, **When** un run suivant le
   rencontre, **Then** il est ignoré.
3. **Given** la même adresse d'article dans deux flux, **When** la collecte s'exécute, **Then**
   l'article n'est transmis qu'une fois.
4. **Given** des sources qui répondent dans un ordre variable, **When** la collecte est répétée sur les mêmes
   contenus, **Then** les articles transmis, leur source et leur ordre sont identiques.
5. **Given** un article traité, puis la même adresse avec `?utm_source=rss` et en `http`, **When** un run suivant la
   rencontre, **Then** elle est reconnue comme déjà traitée.

---

### User Story 2 - Retrouver les articles après un incident (Priority: P1)

Après un échec ou un run manqué, les articles concernés reviennent d'eux-mêmes, sans intervention.

**Why this priority**: un article marqué à tort comme traité disparaît sans laisser de trace.

**Independent Test**: faire échouer la notation de dix articles, relancer un run normal et vérifier que
les dix sont de nouveau transmis.

**Acceptance Scenarios**:

1. **Given** un article dont la notation a échoué, ou retenu par un run en échec, **When** le run suivant s'exécute et
   que l'article est encore dans son flux et dans la fenêtre, **Then** il est de nouveau transmis.
2. **Given** une panne de 5 jours, **When** le service est rétabli, **Then** la collecte remonte, pour
   chaque source, jusqu'à sa dernière lecture réussie par un run non en échec.
3. **Given** un article dont le compteur d'échecs atteint 3, **When** le run se termine, **Then** l'article
   est abandonné, journalisé et n'est plus transmis.
4. **Given** un run en échec, **When** il se termine, **Then** la mémoire des articles traités et la date
   de dernière lecture des sources sont inchangées.
5. **Given** un seul article à noter, toujours refusé par le LLM, **When** trois runs de suite échouent à
   cause de lui, **Then** il est abandonné et le run suivant n'est plus en échec à cause de lui.
6. **Given** un service LLM en panne, ou un modèle qui répond mal à plus de 5 articles, **When** les runs
   échouent, **Then** aucun compteur d'échecs n'augmente et aucun article n'est abandonné.
7. **Given** une seule source en erreur pendant 5 jours alors que les autres fonctionnent, **When** elle
   répond de nouveau, **Then** ses articles publiés pendant ces 5 jours et encore dans son flux sont
   transmis, dans la limite des plafonds.

---

### User Story 3 - Contenir les pics de volume (Priority: P2)

Un afflux d'articles ne gonfle pas la dépense et une source très active n'évince pas les autres.

**Why this priority**: le nombre d'articles transmis détermine le nombre d'appels payants du run.

**Independent Test**: fournir 800 articles, dont 300 d'une même source, et vérifier les deux plafonds,
l'ordre de priorité et la journalisation des reports.

**Acceptance Scenarios**:

1. **Given** 500 articles nouveaux répartis sur de nombreuses sources, **When** la collecte s'exécute,
   **Then** les 400 plus récents sont transmis, dans la limite de 50 par source.
2. **Given** des articles au-delà d'un plafond, **When** le run se termine sans échec, **Then** chacun
   est journalisé comme reporté et n'est pas marqué comme traité.
3. **Given** des articles reportés encore dans la fenêtre, **When** un run suivant a de la place,
   **Then** ils sont transmis.

---

### User Story 4 - Savoir quelles sources ne fonctionnent plus (Priority: P2)

Le mainteneur repère les sources à corriger ou à retirer, sans que leur défaut bloque les autres.

**Why this priority**: une source en panne ressemble à une source sans actualité.

**Independent Test**: simuler une source en erreur, une source muette et une source saine sur plusieurs
runs, et vérifier l'état attribué à chacune.

**Acceptance Scenarios**:

1. **Given** une source inaccessible, trop lente ou illisible, **When** la collecte s'exécute, **Then**
   les autres sources sont traitées et l'erreur est journalisée avec sa cause.
2. **Given** une source en erreur dont la dernière lecture réussie remonte à 3 jours, **When** un run
   se termine, **Then** elle est signalée comme défaillante.
3. **Given** une source sans erreur mais sans nouvel article depuis plus de 30 jours, **When** un run
   s'exécute, **Then** elle est signalée comme muette.
4. **Given** une source signalée, **When** elle fonctionne et publie de nouveau, **Then** elle n'est plus
   signalée.
5. **Given** une source ajoutée dont l'adresse est erronée, **When** le premier run se termine, **Then** elle est
   signalée comme défaillante sans attendre 3 jours.

---

### User Story 5 - Gérer la liste des sources (Priority: P2)

Le mainteneur ajoute ou retire une source en modifiant un seul fichier.

**Why this priority**: la qualité de la veille dépend d'ajustements réguliers des sources.

**Independent Test**: ajouter puis retirer une source, et vérifier l'effet au run suivant.

**Acceptance Scenarios**:

1. **Given** une source ajoutée au fichier, **When** le run suivant s'exécute, **Then** elle est
   collectée sans autre modification.
2. **Given** une source retirée, **When** le run suivant s'exécute, **Then** elle n'est plus collectée et
   son suivi est supprimé.
3. **Given** le fichier de sources, **When** il est importé dans un lecteur RSS standard, **Then** les
   sources sont reconnues.

### Edge Cases

- **Premier run, source nouvelle ou état illisible** : la fenêtre est de 72 heures ; un état illisible est journalisé
  comme erreur, un état absent est simplement mentionné.
- **Article sans date** : il est admis, mais passe après les articles datés.
- **Article sans adresse** : il est identifié par son titre. Sans adresse ni titre, il est écarté et
  journalisé.
- **Article sans date qui reste des mois dans son flux** : il reste mémorisé tant qu'il y figure et n'est
  donc pas retraité.
- **Reprise après une longue panne avec plus de 400 articles** : les plus récents passent d'abord. Les
  articles reportés de plus de 72 heures ne seront pas revus ; leur report journalisé en garde la trace.
- **Flux imparfait mais lisible** : ses articles sont utilisés et la source n'est pas en erreur.
- **Flux valide mais vide** : la source n'est pas en erreur ; elle peut devenir muette.
- **Fichier de sources absent ou illisible** : le run est en échec.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: Le système MUST lire les sources dans un unique fichier, importable dans
  un lecteur RSS standard.
- **FR-002**: Le système MUST poursuivre la collecte quand une source est inaccessible, en erreur ou
  illisible, et journaliser la cause.
- **FR-003**: Le système MUST limiter à 15 secondes l'attente de chaque source.
- **FR-015**: Le système MUST interroger plusieurs sources en même temps, 10 au plus. Le résultat de la
  collecte MUST NOT dépendre de l'ordre des réponses.

**Fenêtre et mémoire**

- **FR-004**: Pour chaque source, le système MUST collecter les articles publiés depuis la plus ancienne de
  ces deux dates : 72 heures avant le run, ou la dernière lecture réussie de cette source par un run non en
  échec.
- **FR-005**: Le système MUST écarter tout article déjà traité et ne transmettre qu'une fois un article
  présent dans plusieurs flux ; la première source du fichier l'emporte.
- **FR-016**: L'identifiant d'un article MUST se fonder sur son adresse normalisée : paramètres de suivi (`utm_*` et
  équivalents) et fragment retirés, `http` traité comme `https`, hôte en minuscules. Les autres paramètres sont
  conservés. Le lien transmis et publié MUST rester l'adresse d'origine.
- **FR-006**: Le système MUST mémoriser un article traité pendant au moins 14 jours après sa dernière
  apparition dans un flux.
- **FR-007**: Le système MUST marquer un article comme traité seulement quand il est archivé, publié, exclu
  (spec 002, FR-040) ou écarté par le plafond de synthèse (spec 002, FR-011).
- **FR-008**: Le système MUST compter, pour chaque article, les runs où sa notation a échoué. Un
  échec de synthèse n'est pas compté. Au troisième, l'article est abandonné : il est journalisé et n'est plus transmis. Son compteur est
  conservé aussi longtemps qu'un article traité (FR-006), et supprimé si l'article aboutit.
- **FR-009**: Un run en échec MUST NOT modifier la mémoire des articles traités ni la date de
  dernière lecture des sources. Il n'augmente les compteurs de FR-008 que pour les échecs propres à un article (spec 002,
  FR-017), et seulement si 5 articles au plus sont concernés ; au-delà, le défaut est attribué au service.

**Plafonds**

- **FR-010**: Le système MUST transmettre au plus 50 articles par source et 400 par run, du plus récent au
  plus ancien, les articles sans date en dernier. À date égale, l'ordre du fichier de sources puis celui du flux
  départagent les articles.
- **FR-011**: Le système MUST journaliser individuellement chaque article reporté, avec son motif, sans le
  marquer comme traité.

**Santé des sources**

- **FR-012**: Le système MUST signaler comme défaillante une source en erreur dont la dernière lecture
  réussie (FR-004) remonte à 3 jours calendaires ou plus, ou qui n'a jamais été lue.
- **FR-013**: Le système MUST signaler comme muette une source sans erreur dont l'article le plus récent
  date de plus de 30 jours. Si le flux n'est pas daté, la date du dernier article nouveau fait foi.
- **FR-014**: Le système MUST ne conserver par source que la date du dernier article, mise à jour à
  chaque run, même en échec, et la date de dernière lecture (FR-004), mise à jour seulement par un run non en
  échec (FR-009).

### Key Entities

- **Source** : nom, adresse ; date du dernier article, date de dernière lecture réussie par un run non en échec.
- **Article** : identifiant stable (adresse normalisée, FR-016, ou titre à défaut), titre, adresse d'origine, résumé,
  date, source.
- **Article traité** : identifiant d'un article arrivé à son état final, date de dernière apparition.
- **Compteur d'échecs** : identifiant d'un article non abouti, nombre d'échecs, date de dernière apparition.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Après une panne du service ou d'une source, quelle qu'en soit la durée, 100 % des articles
  parus depuis, non traités et encore présents dans leurs flux, sont transmis ou journalisés comme reportés
  dès le premier run non en échec.
- **SC-002**: Tant que son adresse normalisée (FR-016) ne change pas, un article n'est présenté comme nouveau que dans un seul bulletin. Il
  peut ensuite être rappelé sous « Déjà paru », quand l'événement qu'il couvre revient (spec 003, FR-023).
- **SC-003**: Aucun run ne transmet plus de 400 articles, même avec dix fois le volume habituel.
- **SC-004**: 100 % des sources en erreur lors d'un run figurent dans son journal.
- **SC-005**: Ajouter ou retirer une source ne demande de modifier qu'un fichier.
- **SC-006**: Avec 42 sources, la collecte dure moins de 90 secondes, même si aucune ne répond.

## Assumptions

- Les flux gardent en général leurs articles plus longtemps que l'intervalle entre deux runs.
- Relire 72 heures à chaque run n'ajoute aucun appel payant : les articles traités sont écartés avant.
- Le plafond de 400 articles convient à un digest par jour : de juin à décembre 2026, `veille` est restée en
  dessous 77 % des jours de semaine et tous les week-ends.
- La liste de départ reprend 42 des 44 sources actives de `veille`, sans leurs catégories. Les deux flux arXiv en
  sont retirés : ils publient environ 1 500 articles par jour à la même heure, dont 50 par flux, pris au hasard,
  auraient été notés.
- **Hors périmètre** : contenu complet des articles (lu avant la notation, spec 002), sources sans RSS, filtre par mots-clés, conservation
  d'un article retiré de son flux.
- **Dépendances** : la spec 003 définit quand un run est en échec.
