# Feature Specification: Publication du digest et alertes

**Feature Branch**: `003-publication-alertes`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Publier un bulletin par run productif dans un flux RSS stable, donner à chaque run un résultat
explicite et prévenir une seule fois par panne, dans le flux et par l'outil d'exécution.

## Clarifications

### Session 2026-12-25

- Q: Quand plus de la moitié des sources sont en erreur pendant un run, mais pas toutes, quel résultat le run doit-il avoir ? → A: « Dégradé » si un bulletin paraît ; le pied du bulletin liste les sources en erreur de ce run. Sans bulletin, voir la session du 2026-12-30.
- Q: Faut-il signaler dans le flux une suite de digests quotidiens sans bulletin, et à partir de combien de jours ? → A: Oui, après 2 journées de suite sans bulletin, par une alerte « Aucun bulletin depuis N jours » qui n'est pas un échec et disparaît au bulletin suivant.
- Q: Un run lancé à la demande après le digest du jour doit-il remplacer le bulletin dans le flux ? → A: Oui, le dernier bulletin remplace toujours le précédent ; limite acceptée.

### Session 2026-12-30

- Q: Quand plus de la moitié des sources sont en erreur et qu'aucun article n'est à publier, le run doit-il être en échec ? → A: Oui : alerte immédiate dans le flux, notification et nouvel essai au créneau suivant.

### Session 2026-12-31

- Q: Quand un échec a interrompu le décompte du silence, combien de jours l'alerte annonce-t-elle ? → A: Ceux écoulés depuis le dernier bulletin ; l'échec ne fait que retarder l'alerte.
- Q: Quand le regroupement échoue et qu'aucun article n'est retenu, quel est le résultat ? → A: « Rien de pertinent », avec la mention de l'échec ; un seul appel raté n'ouvre pas de panne.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Lire le digest dans son lecteur RSS (Priority: P1)

Le lecteur reçoit un bulletin par run productif, organisé par jour et par note, à une adresse qui ne change pas.

**Why this priority**: c'est l'unique canal de lecture.

**Independent Test**: publier un bulletin à partir de synthèses de test et l'ouvrir dans un lecteur RSS
standard.

**Acceptance Scenarios**:

1. **Given** au moins un article retenu et un run qui n'est pas en échec, **When** il se termine, **Then** un nouveau bulletin
   apparaît, avec la liste des sujets classés selon FR-022 et des liens cliquables.
2. **Given** un run sans article retenu, **When** il se termine, **Then** le bulletin précédent reste en
   place, inchangé.
3. **Given** un titre d'article contenant des balises ou un lien non web, **When** le bulletin est publié,
   **Then** les balises s'affichent comme du texte et le lien n'est pas actif.
4. **Given** un bulletin ouvert, **When** il s'affiche, **Then** le lecteur ne voit que les titres, un par ligne,
   au bord gauche du texte, et chaque titre énonce l'élément stratégique du sujet, par exemple « ▶ 5/5 - Identité
   européenne : banques, télécoms, énergie et transports concernés dès fin 2027 ».
5. **Given** un titre replié, **When** le lecteur clique dessus, **Then** le résumé stratégique, les conséquences et les
   liens vers les sources apparaissent sous le titre ; un second clic les masque.
6. **Given** une entrée dont l'article écrit une conséquence, **When** elle est dépliée, **Then** le lecteur voit une ligne
   « Conséquence explicite : … », puis une ligne « Conséquence déduite IA : … ». Si l'article n'en écrit aucune, seule la
   seconde apparaît.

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
4. **Given** deux journées de suite terminées sur « rien de nouveau » ou « rien de pertinent », **When** le run de la
   seconde se termine, **Then** une alerte « Aucun bulletin depuis 2 jours » apparaît dans le flux, le run n'est pas en
   échec, et l'alerte disparaît au bulletin suivant.

---

### User Story 3 - Distinguer une journée calme d'un problème (Priority: P1)

Le mainteneur voit d'un coup d'œil si un run a publié, n'avait rien à publier ou a mal fonctionné.

**Why this priority**: confondre « rien de pertinent » et « rien noté » a masqué la panne de 2026.

**Independent Test**: produire chacun des cinq résultats avec des bilans de run simulés.

**Acceptance Scenarios**:

1. **Given** des articles tous notés et aucun retenu, **When** le run se termine, **Then** son résultat est
   « rien de pertinent ».
2. **Given** 2 notations en échec sur 50 et un bulletin publié, **When** le run se termine, **Then** son
   résultat est « dégradé », avec le nombre d'échecs.
3. **Given** 30 notations en échec sur 50, **When** le run se termine, **Then** son résultat est « échec »
   et aucun bulletin n'est publié.
4. **Given** toutes les sources en erreur, **When** le run se termine, **Then** son résultat est « échec »,
   et non « rien de nouveau ».
5. **Given** 30 sources en erreur sur 42 et un bulletin publié, **When** le run se termine, **Then** son résultat est
   « dégradé » et le pied du bulletin liste ces 30 sources avec leur cause, sans attendre 3 jours.
6. **Given** 30 sources en erreur sur 42 et aucun article retenu, **When** le run se termine, **Then** son résultat est
   « échec », et non « rien de pertinent » ni « rien de nouveau », et le créneau suivant de la journée fait un nouvel essai.

---

### User Story 4 - Repérer l'essentiel d'un coup d'œil (Priority: P2)

Le lecteur voit la note de chaque entrée avant son titre et commence par les plus récentes, puis les
plus importantes. Le bulletin n'explique pas les notes.

**Why this priority**: le lecteur veut aller vite et gagner de la place à l'écran ; les explications occupent une
grande part du bulletin de `veille`.

**Independent Test**: publier cinq sujets de notes et de tailles différentes, dont un sans texte de synthèse, et
vérifier l'ordre, la présence des cinq sujets et l'absence de tout calcul de note.

**Acceptance Scenarios**:

1. **Given** des sujets du jour et de la veille notés 4 et 5, **When** le bulletin est publié, **Then** viennent les 5
   du jour, les 4 du jour, les 5 de la veille, puis les 4 de la veille, sans intertitre ni calcul de note.
2. **Given** deux sujets du même jour notés 4, l'un de trois articles et l'autre d'un seul, **When** le bulletin est publié,
   **Then** celui de trois articles vient en premier.
3. **Given** une entrée qui regroupe trois nouveaux articles notés 4, 4 et 5, **When** elle est publiée, **Then** elle
   porte la note 5/5 et son titre se termine par « (3) ».
4. **Given** une entrée qui ne cite qu'un article, **When** elle est publiée, **Then** son titre ne porte aucun
   nombre.
5. **Given** un sujet oublié par la synthèse ou dont la synthèse a échoué, **When** le bulletin est publié, **Then** il y figure tout de même,
   avec sa note, un titre et ses sources.
6. **Given** une entrée qui cite un article de ZDNet France noté 4 et un de Next.ink noté 5, **When** elle est
   publiée, **Then** le lecteur voit « 5/5 Next.ink · 4/5 ZDNet France », sans adresse, et chaque nom ouvre
   l'article correspondant.
7. **Given** une entrée qui réunit un nouvel article et deux articles publiés un jour précédent, **When** elle est
   publiée, **Then** son titre se termine par « (3*) » et le lecteur voit d'abord le lien du nouvel article, puis,
   à la ligne, « Déjà paru : 4/5 ZDNet France (20/12) · 4/5 Le Monde Informatique (19/12) ».
8. **Given** un sujet du jour sans élément stratégique et un sujet de la veille qui en a un, tous deux notés 4, **When** le
   bulletin est publié, **Then** celui de la veille vient en premier.
9. **Given** un sujet dont les quatre nouveaux articles, de quatre sources, sont notés 2, **When** il est publié, **Then**
   il porte la note 4/5 et chaque lien garde la note de son article, 2/5.
10. **Given** un article payant dont l'essentiel est lisible, **When** il est publié, **Then** le nom de sa source est suivi
    de « (payant) ».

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
3. **Given** un run sans anomalie, **When** le bulletin est publié, **Then** il ne se termine que par les
   liens de FR-024.

### Edge Cases

- **Aucun bulletin encore publié** : le flux reste valide et peut ne contenir qu'une alerte. Le décompte du silence
  part du premier run.
- **Run à la demande sans bulletin** : il ne crée pas de journée de plus ; seule compte la journée de 6 h à 6 h.
- **Run à la demande après le digest du jour** : son bulletin remplace le précédent. Limite acceptée : les sujets du
  bulletin remplacé sont perdus pour un lecteur qui ne s'est pas actualisé entre les deux.
- **Cause qui change pendant une panne** : l'alerte reste unique ; elle garde la cause initiale en titre et
  ajoute la dernière cause.
- **Enregistrement du bulletin ou de l'état impossible** : le run est en échec et le flux en ligne reste
  inchangé. L'alerte y manque donc, mais l'échec reste visible dans l'outil d'exécution.
- **Très peu d'articles** : un seul échec sur une seule notation dépasse la moitié et ouvre une panne ;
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
- **FR-002**: Le flux MUST contenir le dernier bulletin et, en premier, l'alerte de panne ou de silence
  (FR-025) en cours.
- **FR-003**: Le système MUST conserver le dernier bulletin tel quel tant qu'un nouveau n'est pas publié.
- **FR-004**: Le système MUST neutraliser tout texte issu d'un flux ou d'un LLM et ne rendre actifs que des
  liens web.
- **FR-005**: Chaque entrée MUST se présenter comme un titre « note/5 - titre », replié à l'ouverture du bulletin. Un
  clic sur le titre MUST afficher en dessous, dans cet ordre, le résumé stratégique, les conséquences et les liens vers les
  sources, sans quitter le bulletin.
- **FR-026**: Chaque conséquence (spec 002, FR-039) MUST occuper sa propre ligne et commencer par « Conséquence
  explicite : » ou « Conséquence déduite IA : ». Ces libellés MUST être ajoutés par le système, jamais repris du texte de la
  synthèse. Une conséquence absente n'a pas de ligne.
- **FR-022**: Les entrées MUST former une seule liste, sans intertitre ni catégorie. Celles qui ont un élément stratégique
  (spec 002, FR-037) MUST précéder toutes les autres. Dans chacun de ces deux groupes, elles sont classées par jour, du plus
  récent au plus ancien, puis par note décroissante, puis par nombre d'articles décroissant. Le jour d'une entrée est
  celui, à l'heure de Paris, de son nouvel article le plus récent ; sans date, c'est le jour du bulletin.
- **FR-020**: Chaque lien MUST s'afficher sous le nom de sa source, cliquable. L'adresse de l'article MUST NOT
  apparaître dans le texte.
- **FR-021**: Dans une entrée qui cite plusieurs articles, la note de chaque article MUST précéder le nom de sa
  source, par note décroissante : « 5/5 Next.ink · 4/5 ZDNet France ». Une entrée qui ne cite qu'un article
  n'affiche sa note que devant le titre.
- **FR-027**: Le nom de la source d'un article signalé comme payant (spec 002, FR-040) MUST être suivi de « (payant) ».
- **FR-023**: Dans une entrée qui réunit des articles nouveaux et anciens, les liens des nouveaux MUST venir en
  premier. Les anciens MUST suivre sur une ligne « Déjà paru : », du plus récent au plus ancien, chacun avec sa note,
  sa source cliquable et la date du bulletin où il a paru. Un article mis à jour (spec 001, FR-017) figure seulement parmi les
  nouveaux.
- **FR-015**: Les entrées MUST s'afficher sans puce, tabulation ni retrait, hormis la flèche de dépliage ajoutée par
  le lecteur RSS.
- **FR-016**: La note d'une entrée MUST être celle de son sujet (spec 002, FR-028). Elle peut dépasser celle de ses
  articles, quand plusieurs sources les reprennent. Elle MUST être calculée par le système, jamais reprise du texte de la
  synthèse.
- **FR-019**: Le titre d'une entrée qui cite plusieurs articles MUST se terminer par leur nombre entre
  parenthèses, par exemple « 5/5 - Anthropic publie Rattle (5) ». Si au moins un de ces articles a déjà paru dans un
  bulletin précédent, une étoile MUST suivre le nombre : « (5*) ». Ce nombre MUST être compté par le système,
  jamais repris du texte de la synthèse.
- **FR-017**: Tout sujet resté sans texte, parce que la synthèse l'a oublié, a été coupée ou a échoué, MUST
  figurer dans la liste à sa place, avec le titre d'origine de son nouvel article le mieux noté et les liens vers ses sources.
- **FR-018**: Le bulletin MUST NOT contenir le calcul des notes ni d'annexe de notation. Ce calcul reste
  disponible dans le journal du run (spec 004, FR-008).
- **FR-006**: Le système MUST ajouter un pied au bulletin seulement si des sources sont à vérifier ou si le
  run est dégradé. Si plus de la moitié des sources sont en erreur, le pied MUST lister chacune avec sa cause, qu'elle
  soit défaillante ou non (spec 001, FR-012). Une source mal saisie MUST toujours y figurer avec sa cause (spec 001,
  FR-001).
- **FR-024**: Le bulletin MUST se terminer par deux liens : le journal de son run, avec sa date et son prix, et la liste des runs
  (spec 004, FR-007 et FR-008), par exemple « Journal du 22/12/2026 (0,031 $) · Tous les journaux ». Si le
  journal n'a pas pu être produit, seul le second lien figure.

**Résultat du run**

- **FR-007**: Le système MUST attribuer à chaque run le premier résultat applicable de cette liste :

| Ordre | Résultat | Condition |
|---|---|---|
| 1 | Échec | Une condition de FR-008 est remplie |
| 2 | Rien de nouveau | Aucun article à noter |
| 3 | Rien de pertinent | Aucun article retenu |
| 4 | Dégradé | Bulletin publié, avec au moins un échec de notation, de regroupement ou de synthèse, même partiel, un report faute de temps, ou plus de la moitié des sources en erreur |
| 5 | Publié | Bulletin publié sans échec |

- **FR-008**: Un run MUST être en échec si les appels LLM ont été arrêtés (spec 002, FR-013 et FR-043), si plus de la
  moitié des notations ont échoué, si aucun des articles à noter n'a pu l'être, si toutes les
  synthèses ont échoué à cause du service (spec 002, FR-017), si toutes les sources sont en erreur, si plus de
  la moitié des sources sont en erreur et qu'aucun article n'est retenu, si le fichier de sources est absent ou
  illisible, si la liste des technologies suivies est absente, vide ou illisible (spec 002, FR-041), si le bulletin ou
  l'état ne peut être enregistré, ou en cas d'erreur imprévue.
- **FR-009**: Un run en échec MUST NOT publier de bulletin.
- **FR-010**: Le résultat « rien de pertinent » MUST mentionner les éventuels échecs de notation ou de regroupement et reports
  faute de temps.

**Alerte**

- **FR-011**: Un run en échec MUST apparaître comme tel dans l'outil d'exécution, qui en notifie le
  mainteneur.
- **FR-012**: Le système MUST publier une seule alerte par panne, c'est-à-dire par suite ininterrompue de
  runs en échec, avec un identifiant fixe.
- **FR-013**: L'alerte MUST indiquer la cause, la date de début, le nombre de runs en échec, l'action
  attendue et un lien vers le journal du dernier run en échec ou, à défaut, vers son exécution, et un lien
  vers la liste des runs.
- **FR-014**: Le système MUST retirer l'alerte de panne au premier run non en échec et journaliser la reprise.
- **FR-025**: Quand 2 journées de suite (spec 004, FR-016) se sont terminées sans bulletin ni run en échec, le système
  MUST placer dans le flux une alerte de silence, distincte de l'alerte de panne et non comptée comme échec. Elle a un
  identifiant fixe, indique le nombre de jours depuis le dernier bulletin, sa date et le résultat des derniers runs, avec un
  lien vers la liste des runs. Elle est mise à jour chaque jour sans bulletin et retirée au bulletin suivant. Une
  journée qui compte un run en échec interrompt le décompte des 2 journées, car la panne a sa propre alerte, mais pas le nombre de jours affiché.

### Key Entities

- **Bulletin** : identifiant, date, titre, entrées classées selon FR-022, pied éventuel.
- **Entrée** : note, titre, nombre d'articles, résumé stratégique et conséquences éventuels, liens vers les articles cités.
- **Résultat de run** : l'une des cinq valeurs, avec une cause pour « dégradé » et « échec ».
- **Panne** : date de début, cause initiale, dernière cause, nombre de runs en échec.
- **Silence** : suite de journées sans bulletin ni échec, déduite de la date du dernier bulletin et des résultats
  de la liste des runs.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Une panne complète du service LLM est signalée dès le premier run touché.
- **SC-002**: Une panne, quelle que soit sa durée, produit exactement une alerte dans le lecteur RSS.
- **SC-003**: Le mainteneur identifie la cause d'un échec en moins de 2 minutes.
- **SC-004**: 100 % des articles fournis à la synthèse figurent dans le bulletin publié.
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
