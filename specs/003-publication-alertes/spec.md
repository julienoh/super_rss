# Feature Specification: Publication du digest et alertes

**Feature Branch**: `003-publication-alertes`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Publier un bulletin par run productif dans un flux RSS stable, donner à chaque run un résultat
explicite et prévenir une seule fois par panne, dans le flux et par l'outil d'exécution.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Lire le digest dans son lecteur RSS (Priority: P1)

Le lecteur reçoit un bulletin par run productif, organisé par note, à une adresse qui ne change pas.

**Why this priority**: c'est l'unique canal de lecture.

**Independent Test**: publier un bulletin à partir de synthèses de test et l'ouvrir dans un lecteur RSS
standard.

**Acceptance Scenarios**:

1. **Given** au moins une synthèse réussie, **When** le run se termine, **Then** un nouveau bulletin
   apparaît, avec la liste des sujets classés par note et des liens cliquables.
2. **Given** un run sans article retenu, **When** il se termine, **Then** le bulletin précédent reste en
   place, inchangé.
3. **Given** un titre d'article contenant des balises ou un lien non web, **When** le bulletin est publié,
   **Then** les balises s'affichent comme du texte et le lien n'est pas actif.
4. **Given** un bulletin ouvert, **When** il s'affiche, **Then** le lecteur ne voit que les titres, un par ligne,
   au bord gauche du texte, par exemple « ▶ 5/5 - Anthropic publie Rattle ».
5. **Given** un titre replié, **When** le lecteur clique dessus, **Then** la synthèse et les liens vers les sources
   apparaissent sous le titre ; un second clic les masque.

---

### User Story 2 - Être prévenu d'une panne (Priority: P1)

Le mainteneur apprend dès le premier run touché que la veille ne fonctionne plus, et pourquoi.

**Why this priority**: une veille muette passe pour une actualité calme ; `veille` est restée 44 jours en
panne sans alerte.

**Independent Test**: simuler trois runs en échec puis un succès, et vérifier les alertes, le bulletin
conservé et la fin de panne.

**Acceptance Scenarios**:

1. **Given** un run en échec, **When** il se termine, **Then** l'outil d'exécution l'affiche en échec et une
   alerte apparaît dans le flux avec la cause et la date de début.
2. **Given** une panne sur plusieurs runs, **When** le lecteur ouvre son flux, **Then** il n'y trouve qu'une
   alerte, et le dernier bulletin reste lisible.
3. **Given** une panne en cours, **When** un run n'est pas en échec, **Then** l'alerte quitte le flux et la
   reprise est journalisée.

---

### User Story 3 - Distinguer une journée calme d'un problème (Priority: P1)

Le mainteneur voit d'un coup d'œil si un run a publié, n'avait rien à publier ou a mal fonctionné.

**Why this priority**: confondre « rien de pertinent » et « rien évalué » a masqué la panne de 2026.

**Independent Test**: produire chacun des cinq résultats avec des bilans de run simulés.

**Acceptance Scenarios**:

1. **Given** des articles tous évalués et aucun retenu, **When** le run se termine, **Then** son résultat est
   « rien de pertinent ».
2. **Given** 2 évaluations en échec sur 50 et un bulletin publié, **When** le run se termine, **Then** son
   résultat est « dégradé », avec le nombre d'échecs.
3. **Given** 30 évaluations en échec sur 50, **When** le run se termine, **Then** son résultat est « échec »
   et aucun bulletin n'est publié.
4. **Given** toutes les sources en erreur, **When** le run se termine, **Then** son résultat est « échec »,
   et non « rien de nouveau ».

---

### User Story 4 - Repérer l'essentiel d'un coup d'œil (Priority: P2)

Le lecteur voit la note de chaque entrée avant son titre et commence par les plus importantes. Le bulletin
n'explique pas les notes.

**Why this priority**: le lecteur veut aller vite et gagner de la place à l'écran ; les explications occupent une
grande part du bulletin de `veille`.

**Independent Test**: publier cinq sujets de notes et de tailles différentes, dont un sans texte de synthèse, et
vérifier l'ordre, la présence des cinq sujets et l'absence de toute raison.

**Acceptance Scenarios**:

1. **Given** des sujets notés 3, 4 et 5, **When** le bulletin est publié, **Then** les sujets notés 5
   viennent en premier, puis les 4, puis les 3, sans intertitre, et aucune raison de score n'apparaît.
2. **Given** deux sujets notés 4, l'un de trois articles et l'autre d'un seul, **When** le bulletin est publié,
   **Then** celui de trois articles vient en premier.
3. **Given** une entrée qui regroupe trois articles notés 3, 4 et 5, **When** elle est publiée, **Then** elle
   porte la note 5/5 et son titre se termine par « (3) ».
4. **Given** une entrée qui ne cite qu'un article, **When** elle est publiée, **Then** son titre ne porte aucun
   nombre.
5. **Given** un sujet oublié par la synthèse, **When** le bulletin est publié, **Then** il y figure tout de même,
   avec sa note, un titre et ses sources.
6. **Given** une entrée qui cite un article de ZDNet France noté 4 et un de Next.ink noté 5, **When** elle est
   publiée, **Then** le lecteur voit « 5/5 Next.ink · 4/5 ZDNet France », sans adresse, et chaque nom ouvre
   l'article correspondant.

---

### User Story 5 - Repérer les anomalies sans ouvrir les journaux (Priority: P3)

Le pied du bulletin signale ce qui demande une action.

**Why this priority**: le mainteneur lit le digest tous les jours, pas les journaux.

**Independent Test**: publier un bulletin avec une source défaillante et un échec partiel, puis un autre
sans anomalie.

**Acceptance Scenarios**:

1. **Given** des sources défaillantes ou muettes, **When** un bulletin est publié, **Then** son pied les
   liste avec leur état.
2. **Given** un run dégradé, **When** le bulletin est publié, **Then** son pied indique les échecs et le
   nombre d'articles reportés.
3. **Given** un run sans anomalie, **When** le bulletin est publié, **Then** il n'a pas de pied.

### Edge Cases

- **Aucun bulletin encore publié** : le flux reste valide et peut ne contenir qu'une alerte.
- **Cause qui change pendant une panne** : l'alerte reste unique ; elle garde la cause initiale en titre et
  ajoute la dernière cause.
- **Enregistrement du bulletin ou de l'état impossible** : le run est en échec et le flux en ligne reste
  inchangé. L'alerte y manque donc, mais l'échec reste visible dans l'outil d'exécution.
- **Très peu d'articles** : un seul échec sur une seule évaluation dépasse la moitié et ouvre une panne ;
  elle se ferme au premier run non en échec. Si l'échec est propre à l'article, celui-ci est abandonné au
  troisième run (spec 001, FR-008) et ne prolonge plus la panne.
- **Synthèse d'un sujet inconnu** : elle est ignorée et journalisée.
- **Lecteur RSS qui ne sait pas replier** : le titre, la synthèse et les liens doivent rester lisibles, dépliés.
- **Erreur imprévue** : le run est en échec avec la cause « erreur interne ».

## Requirements *(mandatory)*

### Functional Requirements

**Bulletin**

- **FR-001**: Le système MUST publier au plus un bulletin par run, dans un flux RSS valide, à une adresse
  stable et avec un identifiant propre.
- **FR-002**: Le flux MUST contenir le dernier bulletin et, pendant une panne, l'alerte placée en premier.
- **FR-003**: Le système MUST conserver le dernier bulletin tel quel tant qu'un nouveau n'est pas publié.
- **FR-004**: Le système MUST neutraliser tout texte issu d'un flux ou d'un LLM et ne rendre actifs que des
  liens web.
- **FR-005**: Chaque entrée MUST se présenter comme un titre « note/5 - titre », replié à l'ouverture du bulletin. Un
  clic sur le titre MUST afficher en dessous la synthèse et les liens vers les sources, sans quitter le bulletin.
- **FR-022**: Les entrées MUST former une seule liste, sans intertitre ni catégorie, classée par note décroissante,
  puis par nombre d'articles décroissant, puis de la plus récente à la plus ancienne.
- **FR-020**: Chaque lien MUST s'afficher sous le nom de sa source, cliquable. L'adresse de l'article MUST NOT
  apparaître dans le texte.
- **FR-021**: Dans une entrée qui cite plusieurs articles, la note de chaque article MUST précéder le nom de sa
  source, par note décroissante : « 5/5 Next.ink · 4/5 ZDNet France ». Une entrée qui ne cite qu'un article
  n'affiche sa note que devant le titre.
- **FR-015**: Les entrées MUST s'afficher sans puce, tabulation ni retrait, hormis la flèche de dépliage ajoutée par
  le lecteur RSS.
- **FR-016**: La note d'une entrée MUST être la plus élevée des articles qu'elle cite. Elle MUST venir de
  l'évaluation, jamais du texte de la synthèse.
- **FR-019**: Le titre d'une entrée qui cite plusieurs articles MUST se terminer par leur nombre entre
  parenthèses, par exemple « 5/5 - Anthropic publie Rattle (5) ». Ce nombre MUST être compté par le système,
  jamais repris du texte de la synthèse.
- **FR-017**: Tout sujet fourni à la synthèse mais absent de son texte MUST figurer dans la liste à sa place, avec
  le titre de son article le mieux noté et les liens vers ses sources.
- **FR-018**: Le bulletin MUST NOT contenir la raison des scores ni d'annexe de notation. La raison reste
  disponible dans le détail du run (spec 004, FR-008).
- **FR-006**: Le système MUST ajouter un pied au bulletin seulement si des sources sont à vérifier ou si le
  run est dégradé.

**Résultat du run**

- **FR-007**: Le système MUST attribuer à chaque run le premier résultat applicable de cette liste :

| Ordre | Résultat | Condition |
|---|---|---|
| 1 | Échec | Une condition de FR-008 est remplie |
| 2 | Rien de nouveau | Aucun article à évaluer |
| 3 | Rien de pertinent | Aucun article retenu |
| 4 | Dégradé | Bulletin publié, avec au moins un échec d'évaluation, de regroupement ou de synthèse, même partiel, ou un report faute de temps |
| 5 | Publié | Bulletin publié sans échec |

- **FR-008**: Un run MUST être en échec si les appels LLM ont été arrêtés (spec 002, FR-013), si plus de la
  moitié des évaluations ont échoué, si aucun des articles à évaluer n'a pu l'être, si toutes les
  synthèses ont échoué, si toutes les sources sont en erreur, si le bulletin ou l'état ne peut être
  enregistré, ou en cas d'erreur imprévue.
- **FR-009**: Un run en échec MUST NOT publier de bulletin.
- **FR-010**: Le résultat « rien de pertinent » MUST mentionner les éventuels échecs d'évaluation et reports
  faute de temps.

**Alerte**

- **FR-011**: Un run en échec MUST apparaître comme tel dans l'outil d'exécution, qui en notifie le
  mainteneur.
- **FR-012**: Le système MUST publier une seule alerte par panne, c'est-à-dire par suite ininterrompue de
  runs en échec, avec un identifiant fixe.
- **FR-013**: L'alerte MUST indiquer la cause, la date de début, le nombre de runs en échec, l'action
  attendue et un lien vers la dernière exécution.
- **FR-014**: Le système MUST retirer l'alerte au premier run non en échec et journaliser la reprise.

### Key Entities

- **Bulletin** : identifiant, date, titre, entrées classées par note, pied éventuel.
- **Entrée** : note, titre, nombre d'articles, synthèse éventuelle, liens vers les articles cités.
- **Résultat de run** : l'une des cinq valeurs, avec une cause pour « dégradé » et « échec ».
- **Panne** : date de début, cause initiale, dernière cause, nombre de runs en échec.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Une panne complète du service LLM est signalée dès le premier run touché.
- **SC-002**: Une panne, quelle que soit sa durée, produit exactement une alerte dans le lecteur RSS.
- **SC-003**: Le mainteneur identifie la cause d'un échec en moins de 2 minutes.
- **SC-004**: 100 % des articles fournis à une synthèse publiée figurent dans le bulletin.
- **SC-006**: 100 % des entrées affichent leur note avant le titre, et aucune n'est en retrait.
- **SC-005**: Le flux est accepté sans erreur par un validateur RSS, avec ou sans alerte.

## Assumptions

- Un seul lecteur, qui est aussi le mainteneur ; le flux est néanmoins public.
- Comme dans `veille`, le flux ne contient que le dernier bulletin. Choix du propriétaire (2026-12-21) : son
  lecteur RSS s'actualise plusieurs fois par jour, donc entre deux publications.
- Le lecteur RSS du propriétaire, NetNewsWire, replie bien le texte sous les titres (vérifié avec un flux de test le
  2026-12-21). Dans un autre lecteur, le texte peut s'afficher déplié ou les titres être masqués.
- Le système supprime ses propres retraits ; la marge ajoutée par le lecteur RSS ne dépend pas de lui.
- **Hors périmètre** : envoi par courriel, page web du digest, archives, personnalisation par lecteur.
- **Dépendances** : spec 001 pour l'état des sources, spec 002 pour les synthèses et les échecs.
