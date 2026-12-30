# Feature Specification: Collecte des sources et reprise

**Feature Branch**: `001-collecte-sources`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Collecter les articles nouveaux des flux suivis, reprendre automatiquement ceux qui n'ont pas
abouti grâce à une fenêtre de 72 heures, plafonner le volume et surveiller l'état des sources.

## Clarifications

### Session 2026-12-22

- Q: Quand une seule source tombe en panne plus de 3 jours, faut-il récupérer à son retour les articles publiés entre-temps ? → A: Oui, remonter pour chaque source à sa dernière lecture réussie si elle date de plus de 72 heures (remplacé le 2026-12-30).
- Q: Que faire des deux flux arXiv, qui publient environ 1 500 articles différents par jour à la même heure ? → A: Les retirer de la liste de départ.
- Q: Au bout de combien de temps une source qui ne répond plus doit-elle être signalée ? → A: Après 3 jours sans lecture réussie ; immédiatement si elle n'a jamais pu être lue.

### Session 2026-12-25

- Q: Deux adresses qui ne diffèrent que par des paramètres de suivi, un fragment ou http au lieu de https désignent-elles le même article ? → A: Oui : l'identité repose sur l'adresse normalisée (sans paramètres de suivi ni fragment, http traité comme https, hôte en minuscules) ; le lien publié reste l'original.

### Session 2026-12-30

- Q: VentureBeat et AI News refusent la lecture automatique : faut-il les garder dans la liste de départ ? → A: Garder VentureBeat, retirer AI News.
- Q: Où classer un article dont la date est postérieure au run, par exemple l'annonce d'un événement à venir ? → A: En dernier, comme un article sans date.
- Q: Quand l'adresse d'une source est corrigée, la collecte reprend-elle là où elle s'était arrêtée pour cette source ? → A: Non : l'adresse identifie la source ; une adresse modifiée est une source nouvelle, lue sur 72 heures.
- Q: Si une seule source est mal saisie dans le fichier de sources, le digest du jour paraît-il quand même ? → A: Oui : elle est ignorée, les autres sont lues, et l'erreur figure dans le journal et au pied du bulletin.
- Q: Quand une source met à jour un article déjà traité, sans changer son adresse, doit-il être présenté de nouveau ? → A: Oui, à chaque changement de son titre ou de son résumé dans le flux.
- Q: D'où repart la collecte d'une source après une panne ? → A: De 72 heures avant sa dernière lecture réussie. Repartir de cette lecture perdait sans trace les articles parus après elle, mais datés d'avant.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recevoir chaque nouveauté une seule fois (Priority: P1)

Le lecteur suit plusieurs dizaines de sources sans les parcourir et ne revoit pas un article déjà
traité, sauf s'il est mis à jour.

**Why this priority**: sans collecte fiable, aucune autre fonction n'a de matière.

**Independent Test**: lancer deux collectes sur les mêmes flux de test, en considérant les articles de
la première comme traités, et vérifier que la seconde ne renvoie que les ajouts.

**Acceptance Scenarios**:

1. **Given** des flux contenant des articles récents, **When** la collecte s'exécute, **Then** tous les
   articles non traités de la fenêtre sont transmis à la notation, avec leur source.
2. **Given** un article déjà traité, inchangé et encore présent dans son flux, **When** un run suivant le
   rencontre, **Then** il est ignoré.
3. **Given** la même adresse d'article dans deux flux, **When** la collecte s'exécute, **Then**
   l'article n'est transmis qu'une fois.
4. **Given** des sources qui répondent dans un ordre variable, **When** la collecte est répétée sur les mêmes
   contenus, **Then** les articles transmis, leur source et leur ordre sont identiques.
5. **Given** un article traité, puis la même adresse avec `?utm_source=rss` et en `http`, **When** un run suivant la
   rencontre, **Then** elle est reconnue comme déjà traitée.
6. **Given** un article traité il y a 8 jours, **When** son titre ou son résumé change dans le flux, **Then** il est transmis
   une fois de plus, puis ignoré jusqu'au changement suivant.

---

### User Story 2 - Retrouver les articles après un incident (Priority: P1)

Après un échec ou un run manqué, les articles concernés reviennent d'eux-mêmes, sans intervention.

**Why this priority**: un article marqué à tort comme traité disparaît sans laisser de trace.

**Independent Test**: faire échouer la notation de dix articles, relancer un run normal et vérifier que
les dix sont de nouveau transmis.

**Acceptance Scenarios**:

1. **Given** un article dont la notation a échoué, même sorti de la fenêtre, ou un article de la fenêtre retenu par un run en
   échec, **When** le run suivant s'exécute et que l'article est encore dans son flux, **Then** il est de nouveau transmis.
2. **Given** une panne de 5 jours, **When** le service est rétabli, **Then** la collecte remonte, pour
   chaque source, à 72 heures avant sa dernière lecture réussie par un run non en échec.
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
8. **Given** un article paru après la dernière lecture réussie de sa source, mais daté d'avant (CERT-FR date ses avis à
   minuit), **When** la collecte reprend après 5 jours de panne, **Then** il est transmis.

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
4. **Given** une source sans nom, ou avec le nom ou l'adresse d'une source qui la précède, **When** le run s'exécute,
   **Then** les autres sont collectées et elle est signalée comme défaillante, avec sa cause.

### Edge Cases

- **Premier run, source nouvelle ou état illisible** : la fenêtre est de 72 heures ; un état illisible est journalisé
  comme erreur, un état absent est simplement mentionné.
- **Adresse d'une source modifiée** : c'est une source nouvelle, lue sur 72 heures. Les articles plus anciens, parus
  pendant une panne de l'ancienne adresse, ne sont pas repris.
- **Article sans date** : il est admis, mais passe après les articles datés.
- **Article daté après le run** (annonce d'un événement à venir) : sa date est ignorée ; il suit les règles d'un article
  sans date, y compris pour repérer une source muette.
- **Article sans adresse** : il est identifié par son titre. Sans adresse ni titre, il est écarté et
  journalisé.
- **Article sans date qui reste des mois dans son flux** : il reste mémorisé tant qu'il y figure et n'est
  donc pas retraité, sauf s'il change (FR-017).
- **Reprise après une longue panne avec plus de 400 articles** : les plus récents passent d'abord. Les
  articles reportés, datés de plus de 72 heures avant ce run, ne seront pas revus ; leur report journalisé en garde la trace.
- **Flux imparfait mais lisible** : ses articles sont utilisés et la source n'est pas en erreur.
- **Entrée mal formée** : une adresse invalide compte comme absente et une date invalide comme manquante. Toute autre erreur
  pendant l'analyse d'un flux met en erreur sa seule source. Chaque erreur est journalisée avec sa cause.
- **Flux valide mais vide** : la source n'est pas en erreur ; elle peut devenir muette.
- **Fichier de sources absent, illisible ou sans aucune source valide** : le run est en échec.

## Requirements *(mandatory)*

### Functional Requirements

**Sources**

- **FR-001**: Le système MUST lire les sources dans un unique fichier, importable dans
  un lecteur RSS standard. Une source mal saisie, c'est-à-dire sans nom ou avec le nom ou l'adresse d'une source qui la
  précède, MUST NOT être lue ni empêcher la lecture des autres. Elle compte comme une source en erreur, et son suivi
  est conservé.
- **FR-002**: Le système MUST poursuivre la collecte quand une source est inaccessible, en erreur ou
  illisible, ou quand l'analyse de son flux échoue, et journaliser la cause.
- **FR-003**: Le système MUST limiter à 15 secondes l'attente de chaque source.
- **FR-015**: Le système MUST interroger plusieurs sources en même temps, 10 au plus. Le résultat de la
  collecte MUST NOT dépendre de l'ordre des réponses.

**Fenêtre et mémoire**

- **FR-004**: Pour chaque source, le système MUST collecter les articles à partir de 72 heures avant sa dernière lecture
  réussie par un run non en échec, ou de 72 heures avant le run si elle n'a jamais été lue. Cette marge couvre les
  articles datés d'avant leur parution.
- **FR-005**: Le système MUST écarter tout article déjà traité et inchangé (FR-017), et ne transmettre qu'une fois un
  article présent dans plusieurs flux ; la première source du fichier l'emporte.
- **FR-016**: L'identifiant d'un article MUST se fonder sur son adresse normalisée : paramètres de suivi (`utm_*` et
  équivalents) et fragment retirés, `http` traité comme `https`, hôte en minuscules. Les autres paramètres sont
  conservés. Le lien transmis et publié MUST rester l'adresse d'origine.
- **FR-017**: Un article traité dont le titre ou le résumé change dans le flux MUST être transmis de nouveau, une fois par
  changement ; les balises et les espaces ne comptent pas. Si plusieurs entrées ont son adresse, il n'a changé que si
  aucune n'a plus la version traitée. Il suit les règles d'un article sans date : la fenêtre ne l'écarte pas, et il
  passe en dernier (FR-010). Un article abandonné (FR-008) n'est pas repris, même s'il change.
- **FR-006**: Le système MUST mémoriser un article traité pendant au moins 14 jours après sa dernière
  apparition dans un flux lu par un run non en échec (FR-009).
- **FR-007**: Le système MUST marquer un article comme traité seulement quand il est archivé, publié, exclu
  (spec 002, FR-040) ou écarté par le plafond de synthèse (spec 002, FR-011).
- **FR-008**: Le système MUST compter, pour chaque article, les runs où sa notation a échoué. Un
  échec de synthèse n'est pas compté. La fenêtre n'écarte pas un article qui a un compteur. Au troisième échec,
  l'article est abandonné : il est journalisé et n'est plus transmis. Son compteur est conservé aussi longtemps
  qu'un article traité (FR-006), et supprimé si l'article aboutit.
- **FR-009**: Un run en échec MUST NOT modifier la mémoire des articles traités ni la date de
  dernière lecture des sources. Il n'augmente les compteurs de FR-008 que pour les échecs propres à un article (spec 002,
  FR-017), et seulement si le run en compte 5 au plus, sans compter les échecs du service ; au-delà, le défaut est
  attribué au service.

**Plafonds**

- **FR-010**: Le système MUST transmettre au plus 50 articles par source et 400 par run, du plus récent au
  plus ancien, les articles sans date, datés après le run ou mis à jour (FR-017) en dernier. À date égale, l'ordre
  du fichier de sources puis celui du flux départagent les articles.
- **FR-011**: Le système MUST journaliser individuellement chaque article reporté, avec son motif, sans le
  marquer comme traité.

**Santé des sources**

- **FR-012**: Le système MUST signaler comme défaillante une source mal saisie (FR-001), et une source en erreur
  dont la dernière lecture réussie (FR-004) remonte à 3 jours calendaires ou plus, ou qui n'a jamais été lue.
- **FR-013**: Le système MUST signaler comme muette une source sans erreur dont l'article le plus récent
  date de plus de 30 jours. Si le flux n'est pas daté, la date du dernier article nouveau fait foi.
- **FR-014**: Le système MUST ne conserver par source que la date du dernier article, mise à jour à
  chaque run, même en échec, et la date de dernière lecture (FR-004), mise à jour seulement par un run non en
  échec (FR-009).

### Key Entities

- **Source** : nom, adresse (elle identifie la source) ; date du dernier article, date de dernière lecture réussie par un run non en échec.
- **Article** : identifiant stable (adresse normalisée, FR-016, ou titre à défaut), titre, adresse d'origine, résumé,
  date, source.
- **Article traité** : identifiant d'un article arrivé à son état final, empreinte de son titre et de son résumé, date de dernière apparition.
- **Compteur d'échecs** : identifiant d'un article non abouti, nombre d'échecs, date de dernière apparition.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Après une panne du service ou d'une source, quelle qu'en soit la durée, et si l'adresse de la source n'a
  pas changé, 100 % des articles parus depuis, non traités et encore présents dans leurs flux, sont transmis ou
  journalisés comme reportés dès le premier run non en échec. Limites : un article que sa source date de plus de
  72 heures avant sa dernière lecture réussie ou, si elle n'a jamais été lue, avant ce premier run.
- **SC-002**: Tant que son adresse normalisée (FR-016), son titre et son résumé ne changent pas, un article n'est
  présenté comme nouveau que dans un seul bulletin. Il peut ensuite être rappelé sous « Déjà paru », quand l'événement
  qu'il couvre revient (spec 003, FR-023). Limites : si une source est seule en erreur plus de 14 jours, ses articles sans
  date ou des 72 heures qui précèdent la panne peuvent revenir une fois (FR-006) ; un article présent dans deux flux avec
  des textes différents peut revenir une fois quand la version traitée n'est plus lue.
- **SC-003**: Aucun run ne transmet plus de 400 articles, même avec dix fois le volume habituel.
- **SC-004**: 100 % des sources en erreur lors d'un run figurent dans son journal.
- **SC-005**: Ajouter ou retirer une source ne demande de modifier qu'un fichier.
- **SC-006**: Avec 41 sources, la collecte dure moins de 90 secondes, même si aucune ne répond.

## Assumptions

- Les flux gardent en général leurs articles plus longtemps que l'intervalle entre deux runs.
- Relire 72 heures à chaque run n'ajoute aucun appel payant : les articles traités et inchangés sont écartés
  avant.
- Les flux ne modifient pas leurs résumés d'eux-mêmes : aucune différence sur 2 679 entrées lues deux fois à 35 secondes
  d'écart (2026-12-30). Le nombre de changements d'un jour à l'autre reste à mesurer pendant l'essai.
- Le plafond de 400 articles convient à un digest par jour : de juin à décembre 2026, `veille` est restée en
  dessous 77 % des jours de semaine et tous les week-ends.
- La liste de départ reprend 41 des 44 sources actives de `veille`, sans leurs catégories. Les deux flux arXiv en
  sont retirés : ils publient environ 1 500 articles par jour à la même heure, dont 50 par flux, pris au hasard,
  auraient été notés. AI News l'est aussi : le site refuse la lecture automatique.
- VentureBeat est gardé (choix du propriétaire, 2026-12-30), bien que son hébergeur refuse aussi les robots : il sera
  signalé comme défaillant dès le premier run, tant que ce refus dure. Ce refus n'est pas contourné.
- **Hors périmètre** : contenu complet des articles (lu avant la notation, spec 002), sources sans RSS, filtre par mots-clés, conservation
  d'un article retiré de son flux.
- **Dépendances** : la spec 003 définit quand un run est en échec.
