# Feature Specification: Notation et synthèse par LLM

**Feature Branch**: `002-evaluation-synthese`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Noter chaque article de 1 à 5, regrouper les articles d'un même événement, garder les sujets notés 4 et plus,
puis rédiger une synthèse par sujet, avec une dépense bornée.

## Clarifications

### Session 2026-12-22

- Q: Quand un événement déjà publié est repris par une autre source, doit-il réapparaître dans le nouveau bulletin ? → A: Oui. Il est rapproché des sujets publiés depuis 14 jours et signalé par « (3*) » : 3 articles au total, anciens compris, l'étoile indiquant au moins un article ancien. La synthèse met en avant les éléments nouveaux.
- Q: Qu'est-ce qui classe les sujets en premier, la note ou le nombre d'articles ? → A: La note, puis le nombre d'articles à note égale ; précisé ensuite par le propriétaire : le jour d'abord, puis la note, puis le nombre (spec 003, FR-022). La note est recalculée à chaque reprise d'après les nouveaux articles : elle peut monter ou descendre.
- Q: Quand un sujet revient, faut-il afficher aussi les liens de ses anciens articles ? → A: Oui, les nouveaux d'abord, puis une ligne « Déjà paru » avec les anciens et leur date (spec 003, FR-023).
- Q: À partir de quelle note un article entre-t-il dans le bulletin ? → A: 4. Les articles notés 3 sont archivés ; le seuil reste réglable.
- Q: Si la synthèse d'un lot échoue, faut-il publier quand même ses sujets ? → A: Oui, le jour même, avec leur titre d'origine, leur note et leurs liens, sans texte et sans reprise le lendemain.
- Q: Faut-il encore classer chaque article par thème ? → A: Non, seules la note et sa raison sont demandées.

### Session 2026-12-25

- Q: Le raisonnement préalable du modèle doit-il être désactivé aussi pour le regroupement et la synthèse ? → A: Il est réglable par rôle : désactivé par défaut pour la notation ; le regroupement et la synthèse gardent le comportement par défaut du modèle. Quand il est actif, son budget est borné et ne peut pas couper la réponse. Remplacé le 2026-12-30 : la synthèse ne raisonne pas au départ, le regroupement raisonne au minimum, et une réponse coupée est signalée (FR-036).

### Session 2026-12-27

- Q: Dans un article, qu'est-ce qui est stratégique pour un décideur ? → A: Une obligation ou une échéance, un risque pour l'entreprise, un mouvement d'acteur, un chiffre ou un retour d'expérience. Le reste de l'article n'est pas résumé.
- Q: Le modèle doit-il s'en tenir à l'article ou en déduire la conséquence pour un décideur ? → A: Les deux, séparément : « Conséquence explicite » quand l'article l'écrit, puis « Conséquence déduite IA ». Les deux sont affichées, sauf si elles sont identiques.
- Q: Où lire la partie stratégique dans le bulletin ? → A: Dans le titre lui-même ; le clic affiche un résumé stratégique, puis les conséquences (spec 003, FR-005 et FR-026).
- Q: Que devient un article retenu sans élément stratégique ? → A: Il est publié en fin de liste, avec une note de 4 au plus (spec 003, FR-022).

### Session 2026-12-29

- Q: Qui fixe la note d'un article ? → A: Le LLM répond à des critères précis, puis le système additionne des points et en tire la note. Les points sont réglés sur les 132 fiches notées par le propriétaire.
- Q: Comment noter la faille d'un produit ? → A: 5 si le produit figure dans la liste des technologies suivies, sinon 2, quelle que soit sa gravité.
- Q: Que change un événement repris par plusieurs sources ? → A: Il relève la note du sujet. C'est ainsi qu'une faille d'un produit non suivi peut paraître.
- Q: Que faire d'un article payant ? → A: Le garder avec la mention « payant » si l'essentiel est lisible, sinon l'exclure et le journaliser.

### Session 2026-12-30

- Q: Où conserver la liste des technologies suivies, pour qu'un inconnu ne puisse pas la lire ? → A: Dans un secret GitHub du dépôt, qui reste public. Le journal n'affiche ni la liste, ni la mention « suivi ou non » (spec 004, FR-020).
- Q: Avant la bascule, faut-il vérifier les notes du modèle sur des articles nouveaux, qui n'ont pas servi à régler la notation ? → A: Non, l'accord de 75 % sur les 132 articles du jeu de référence suffit (SC-008).
- Q: Quelle dépense maximale accepter pour les appels LLM de super_rss ? → A: 1 $ par run (FR-043).
- Q: Quel modèle doit noter les articles au démarrage ? → A: Mistral 5 Nano, raisonnement au minimum : 101 décisions sur 132 identiques à celles du propriétaire, pour 99 exigées (SC-008).
- Q: Quand une source met à jour un article déjà publié, comment retrouver son sujet ? → A: Par son adresse, sans le demander au LLM.
- Q: La synthèse doit-elle raisonner au démarrage ? → A: Non, pour qu'un lot tienne en 60 secondes (FR-036).
- Q: Un lot de 20 sujets a dépassé 60 secondes lors des essais ; que changer ? → A: Des lots de 10 articles au plus. Le maximum
  passe de 14 à 25 lots, et de 435 à 446 appels par run (FR-005, SC-001).
- Q: Des produits comptés comme suivis lors de la première mesure de SC-008 manquent dans la liste actuelle ; est-ce voulu ? → A:
  Oui. Leurs failles sont notées 2, sauf exception (FR-041).
- Q: Comment mesurer alors l'accord avec les notes du propriétaire ? → A: Seulement sur les 105 articles du jeu de référence sans
  produit attaqué ; pour les autres, la liste fixe la note. Le seuil reste de 75 %. Cette réponse remplace les 132 articles et
  les 99 décisions exigées cités plus haut (SC-008).
- Q: Le raisonnement du regroupement a pris toute la taille de la réponse lors d'un essai ; que changer ? → A: Le régler au minimum,
  comme pour la notation (FR-036).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ne garder que les articles utiles (Priority: P1)

Le lecteur, responsable sécurité ou technique, ne voit que les articles qui méritent son attention.

**Why this priority**: le tri est la raison d'être du projet.

**Independent Test**: noter un lot d'articles avec des réponses simulées aux critères, et vérifier la note calculée et
lesquels sont retenus, archivés, exclus ou en échec.

**Acceptance Scenarios**:

1. **Given** un sujet formé, **When** sa note est de 4 ou 5, **Then** ses articles sont retenus pour la synthèse.
2. **Given** un sujet formé, **When** sa note est de 1, 2 ou 3, **Then** ses articles sont archivés.
3. **Given** une réponse illisible ou à laquelle un critère manque, **When** elle est reçue, **Then**
   la notation compte comme un échec, jamais comme un rejet.
4. **Given** un article dont la page est lisible, **When** il est noté, **Then** sa note s'appuie sur le texte de la
   page, sans menus ni publicités, et non sur le seul résumé du flux.
5. **Given** un article dont la page est bloquée, trop lente ou sans texte, **When** il est noté, **Then** sa note
   s'appuie sur le résumé du flux et le repli est journalisé avec sa cause.
6. **Given** un article non exclu, **When** son résultat de notation est reçu, **Then** il contient aussi une fiche :
   élément stratégique, conséquence écrite dans l'article et faits, sans appel supplémentaire.
7. **Given** un article sans élément stratégique, **When** ses points donnent 5, **Then** sa note est ramenée à 4.
8. **Given** un élément stratégique dont la phrase de preuve ne figure pas dans le texte lu, **When** la réponse est
   contrôlée, **Then** la note reste valide et le cas est signalé dans le journal du run.
9. **Given** un article sur un sujet IA qui annonce un changement de prix, **When** il est noté, **Then** il a 4 points
   et la note 4.
10. **Given** Windows dans la liste des technologies suivies, **When** un article annonce une faille de Windows, **Then**
    il est noté 5.
11. **Given** MongoDB absent de cette liste, **When** une faille critique de MongoDB est rapportée par trois sources,
    **Then** ses articles sont notés 2, le sujet 3, et il est archivé. **Given** quatre sources, **Then** le sujet est
    noté 4 et paraît.
12. **Given** un article hors périmètre, ou payant et dont l'essentiel n'est pas lisible, **When** il est contrôlé,
    **Then** il est exclu sans note et journalisé avec son motif.

---

### User Story 2 - Lire une synthèse sans répétition (Priority: P1)

Le lecteur trouve en français, sujet par sujet, la seule partie utile à un décideur, sans résumé du reste de l'article.
Un événement couvert par plusieurs sources y apparaît une seule fois.

**Why this priority**: la synthèse est ce que le lecteur lit réellement.

**Independent Test**: fournir trois articles sur le même événement et deux sur d'autres sujets, puis
vérifier que la synthèse contient trois entrées et que la première cite ses trois sources.

**Acceptance Scenarios**:

1. **Given** des articles retenus, **When** la synthèse est produite, **Then** chaque sujet a son titre et son
   texte en français, avec un lien vers chaque source.
2. **Given** plusieurs articles sur le même événement, quelles que soient leurs sources, **When** la synthèse est
   produite, **Then** ils forment un seul sujet qui cite chaque source.
3. **Given** 200 articles retenus, **When** la synthèse est produite, **Then** elle porte sur 140 articles au
   plus, en commençant par les sujets qui ont un élément stratégique, puis par les mieux notés, et les autres sont
   journalisés.
4. **Given** des articles notés avec leur fiche, **When** le regroupement puis la synthèse sont demandés, **Then**
   ils reçoivent les fiches ou, si l'une manque, le résumé du flux, jamais le texte des pages.
5. **Given** un lot de sujets dont la synthèse échoue, **When** le run se poursuit, **Then** les autres lots sont
   synthétisés et les sujets du lot en échec sont publiés sans texte.
7. **Given** un seul lot, dont le modèle refuse le contenu, **When** le run se termine, **Then** ses sujets sont publiés
   sans texte et le run est « dégradé ». **Given** le même lot, mais un service en panne, **Then** le run est en échec.
6. **Given** un regroupement en échec, **When** le run se poursuit, **Then** chaque article forme son propre sujet
   et le run est signalé en échec partiel.
8. **Given** un long article dont un seul paragraphe annonce une obligation et sa date, **When** la synthèse est
   produite, **Then** le titre énonce cette obligation et le texte ne résume pas le reste.
9. **Given** un article qui écrit une conséquence pour les entreprises, **When** la synthèse est produite, **Then** elle
   contient cette conséquence et, à part, celle que le modèle déduit. **Given** un article qui n'en écrit aucune, **Then**
   elle ne contient que la conséquence déduite.
10. **Given** un sujet sans élément stratégique, **When** la synthèse est produite, **Then** son texte est une phrase
    factuelle, sans conséquence.

---

### User Story 3 - Maîtriser la dépense (Priority: P1)

Le mainteneur connaît d'avance le nombre maximal d'appels payants d'un run, même en cas d'erreurs.

**Why this priority**: les appels LLM sont le seul coût du projet.

**Independent Test**: simuler des crédits épuisés, puis un service instable, et compter les appels.

**Acceptance Scenarios**:

1. **Given** des crédits épuisés ou une clé refusée, **When** le premier refus est reçu, **Then** aucun
   nouvel appel ne commence et la cause est transmise au résultat du run.
2. **Given** une erreur passagère, **When** un appel échoue, **Then** il est retenté au plus 2 fois, et au
   plus 20 nouvelles tentatives ont lieu sur tout le run.
3. **Given** un run au plafond d'articles, **When** il se termine, **Then** le nombre d'appels ne dépasse
   pas 400 notations, 1 regroupement, 25 synthèses et 20 nouvelles tentatives.
4. **Given** un service lent, **When** le run dure depuis 20 minutes, **Then** les articles non notés sont
   reportés et les articles déjà notés sont regroupés, puis synthétisés s'ils sont retenus.
5. **Given** une clé refusée ou un nom de modèle erroné pour l'un des trois rôles, **When** le run commence, **Then** il
   s'arrête en échec avant tout appel payant, avec la cause.
6. **Given** le raisonnement actif pour la synthèse, **When** le modèle raisonne longuement, **Then** la
   taille totale de la réponse reste bornée et, si la synthèse est coupée, elle est signalée comme échec partiel.
7. **Given** un run dont les appels ont déjà coûté 1 $, **When** il reste des appels à faire, **Then** aucun nouvel appel
   ne commence et le run est en échec, avec la cause « plafond de dépense atteint ».

---

### User Story 4 - Ajuster les critères et les modèles (Priority: P2)

Le mainteneur affine la sélection ou change de modèle sans toucher à la logique du pipeline.

**Why this priority**: les modèles évoluent vite et les critères s'affinent à l'usage.

**Independent Test**: changer le modèle de notation puis un critère, et vérifier que seuls la
configuration et le prompt ont été modifiés.

**Acceptance Scenarios**:

1. **Given** un autre modèle disponible, **When** la configuration est changée, **Then** le pipeline
   l'utilise sans autre modification.
2. **Given** un critère modifié dans le prompt de notation, **When** le run suivant s'exécute, **Then** il
   s'applique sans autre modification.
3. **Given** trois modèles différents pour la notation, le regroupement et la synthèse, **When** un run s'exécute,
   **Then** chaque rôle utilise le sien.
4. **Given** un modèle de regroupement à essayer, **When** le mainteneur change ce seul réglage, **Then** le run
   suivant l'utilise, la notation et la synthèse gardent leur modèle, et le journal du run montre les groupes obtenus.
5. **Given** une technologie ajoutée à la liste des technologies suivies, **When** le run suivant s'exécute, **Then** une
   faille de ce produit est notée 5, sans autre modification.

---

### User Story 5 - Résister aux contenus piégés (Priority: P2)

Un article malveillant ne peut pas détourner la notation ni glisser un lien dans la synthèse.

**Why this priority**: les flux sont des contenus externes, relayés dans un flux public.

**Independent Test**: fournir un article contenant une consigne adressée au LLM et de fausses balises,
simuler une synthèse avec un lien inconnu, et vérifier la demande envoyée et le texte obtenu.

**Acceptance Scenarios**:

1. **Given** un article contenant des consignes ou des balises, **When** il est transmis au LLM, **Then** il
   est délimité comme une donnée et ne peut pas fermer cette délimitation.
2. **Given** une synthèse contenant un lien absent des articles fournis, **When** elle est contrôlée,
   **Then** le lien est retiré et son texte conservé.
3. **Given** un article dont l'adresse mène, directement ou par redirection, à une machine locale ou à un réseau
   privé, **When** sa page doit être lue, **Then** elle n'est pas ouverte et le résumé du flux est utilisé.
4. **Given** un contenu qui cache une consigne dans des caractères invisibles, **When** il est transmis au LLM,
   **Then** ces caractères ont été retirés.
5. **Given** une page dont le texte extrait est un menu ou une liste d'articles liés, **When** ce texte est contrôlé,
   **Then** le résumé du flux est utilisé et le repli est journalisé.

---

### User Story 6 - Suivre un événement dans la durée (Priority: P2)

Le lecteur retrouve un événement déjà publié quand il évolue, et voit d'abord ce qui a changé.

**Why this priority**: un incident ou une annonce se précise souvent en plusieurs jours.

**Independent Test**: publier un sujet de deux articles notés 4, puis fournir le lendemain un article noté 5 sur le
même événement, et vérifier la note, le nombre, l'étoile et le contenu transmis à la synthèse.

**Acceptance Scenarios**:

1. **Given** un sujet de deux articles publié il y a 6 jours, **When** un nouvel article sur le même événement est
   retenu, **Then** le sujet réapparaît avec 3 articles, dont deux signalés comme anciens.
2. **Given** un sujet publié avec la note 5, **When** il revient avec un seul nouvel article noté 4, **Then** sa note
   est de 4 et il est classé en conséquence.
3. **Given** un sujet qui revient, **When** sa synthèse est produite, **Then** la dernière synthèse publiée est
   fournie au LLM, et le nouveau titre et le nouveau texte commencent par ce qui a changé.
4. **Given** un sujet publié pour la dernière fois il y a plus de 14 jours, **When** un article sur le même événement
   est retenu, **Then** il forme un sujet nouveau, sans étoile.
5. **Given** un sujet déjà publié, **When** aucun nouvel article ne le concerne, **Then** il ne réapparaît pas.
6. **Given** un article publié il y a 6 jours puis mis à jour par sa source, **When** il est de nouveau retenu, même si le
   regroupement a échoué, **Then** il rejoint son sujet publié et y compte une seule fois.

### Edge Cases

- **Page illisible et article sans résumé** : il est noté sur son titre et sa source.
- **Page réservée aux abonnés** : le texte visible est utilisé, même partiel. Si l'essentiel s'y lit, l'article est noté et
  signalé « payant » ; sinon il est exclu (FR-040).
- **Faille d'un outil d'IA ou compromission d'un prestataire français, hors de la liste des technologies suivies** : la note
  de 2 ne s'applique pas ; elle est calculée par points (FR-041).
- **Liste des technologies suivies vide** : un secret vide ne se distingue pas d'un secret absent ; le run est en échec
  (FR-041). Pour ne suivre aucune technologie, la liste ne contient qu'un commentaire.
- **Deux flux d'un même site** : ils comptent pour une seule source (FR-042).
- **Événement repris sur plusieurs jours, une source par jour** : seuls les nouveaux articles du run comptent, donc la
  note n'est pas relevée. Limite acceptée.
- **Fiche absente alors que l'article est retenu** : la note reste valide ; le résumé du flux, coupé à la
  taille d'une fiche, la remplace ou, à défaut, le titre seul. L'article compte comme sans élément stratégique et le
  cas est journalisé.
- **Article qui rapporte une opinion ou une promesse** : elle peut être stratégique, si elle est attribuée à son auteur.
- **Conséquences identiques** : seule la conséquence explicite est conservée.
- **Conséquence manquante dans la réponse de synthèse** : le sujet est publié sans elle et le cas est journalisé.
- **Réponse vide** : elle compte comme un échec, sans nouvelle tentative pendant ce run.
- **Contenu refusé par la modération** : seul l'article concerné est en échec ; les appels continuent.
- **Modèle inconnu ou configuration invalide** : détecté avant le premier appel payant (FR-035) ; sinon, même
  traitement que des crédits épuisés.
- **Synthèse coupée par la limite de taille** : elle est publiée et signalée comme échec partiel ;
  les sujets manquants y figurent sans texte (spec 003, FR-017).
- **Regroupement imparfait** : un doublon peut subsister ; aucun article ne disparaît, car un article non classé
  forme son propre sujet.
- **Regroupement en échec** : aucune note n'est relevée ; seuls paraissent les articles notés 4 ou plus.
- **Aucun article retenu** : aucune synthèse n'est demandée.
- **Un seul article noté 2 ou plus** : le regroupement n'est demandé que s'il existe des sujets publiés depuis 14 jours.
- **Suite dont la note reste sous le seuil** : ses articles sont archivés comme les autres ; le sujet déjà publié ne
  réapparaît pas.
- **Reprise sans élément nouveau** : le sujet réapparaît ; sa synthèse le dit en une phrase.
- **Groupe rapproché de plusieurs sujets publiés** : il est rattaché au plus récent, y compris si ce sont des articles mis à
  jour qui l'y relient.
- **Mémoire des sujets absente ou illisible** : le run continue sans rapprochement ; une mémoire illisible est
  journalisée comme erreur.
- **Sujet de plus de 10 articles** : son texte se fonde sur les 10 mieux notés, mais tous sont cités.

## Requirements *(mandatory)*

### Functional Requirements

**Notation**

- **FR-001**: Le système MUST attribuer à chaque article non exclu une note entière de 1 à 5. Le LLM MUST répondre aux
  critères ci-dessous ; il ne propose ni note ni points. Le système MUST calculer la note, par la première règle
  applicable :
  1. l'article porte sur une faille ou une attaque visant un produit : FR-041 ;
  2. sinon, la somme des points : 0 ou moins donne 1, 1 donne 2, 2 donne 3, 3 ou 4 donnent 4, 5 et plus donnent 5.

| Critère | Question | Points |
|---|---|---|
| Sujet IA | Le sujet principal est-il l'IA : capacités, sécurité, coûts, règles ou usage en entreprise ? | +2 |
| Incident en France | Un incident touche-t-il une organisation française ? | +2 |
| Obligation | L'article annonce-t-il une règle ou une échéance à respecter ? | +2 |
| Mouvement | Un acteur change-t-il un prix, une règle, une offre, une alliance ou une dépendance ? | +2 |
| Risque | Décrit-il un risque pour une entreprise type ? | +1 |
| Action | Y a-t-il quelque chose à prévoir (+1) ou à faire tout de suite (+2) ? | +1 ou +2 |
| Chiffre | Donne-t-il un chiffre ou un retour d'expérience réutilisable ? | +1 |
| Effet limité | L'effet se limite-t-il à un autre pays ou à un secteur éloigné ? | −1 |
| Promotion | Est-ce un contenu promotionnel ? | −3 |

- **FR-041**: Quand l'essentiel d'un article est une faille, un piège ou une compromission visant un produit ou un service
  informatique précis, le LLM MUST nommer ce produit. L'organisation victime n'est pas un produit. Le système MUST le
  chercher, par son nom ou l'un de ses autres noms, dans la liste des technologies suivies : trouvé, l'article est noté
  5 ; absent, il est noté 2, sans tenir compte de la gravité ni de l'exploitation de la faille. Exception : un article
  absent de la liste mais qui remplit « Sujet IA » ou « Incident en France » est noté par points. Cette liste, unique, MUST
  accepter une technologie par ligne, avec ses autres noms. Elle MUST être conservée dans un secret du dépôt et MUST NOT
  figurer dans un fichier du dépôt, l'état, le flux ou un journal, y compris celui de l'outil d'exécution. Si elle est
  absente, vide ou illisible, le run est en échec avant tout appel payant (spec 003, FR-008).
- **FR-040**: Avant tout calcul, le système MUST exclure un article hors périmètre (ni IA, ni cybersécurité, ni
  informatique d'entreprise) et un article payant dont l'essentiel n'est pas lisible, d'après la réponse du LLM. Un article
  exclu n'a pas de note, compte comme traité et est journalisé avec son motif. Un article payant dont l'essentiel est
  lisible MUST être noté et signalé comme payant dans le bulletin (spec 003, FR-027).
- **FR-033**: La même réponse MUST contenir, en français et uniquement d'après l'article, l'élément stratégique en 300
  caractères au plus, vide s'il n'y en a pas, la conséquence pour un décideur en 200 caractères au plus, vide si
  l'article ne l'écrit pas, et les faits en 500 caractères au plus : qui, quoi, produits, versions, chiffres et dates.
  L'ensemble forme la fiche. L'élément stratégique MUST être demandé avant les critères, pour que les réponses en tiennent
  compte. Aucun appel n'est ajouté.
- **FR-037**: Est stratégique ce qui aide un décideur (RSSI, DSI, CTO) à décider : une obligation ou une échéance, un
  risque pour l'entreprise, un mouvement d'acteur (position, prix, règles, alliance, rachat), un chiffre ou un retour
  d'expérience. Une opinion ou une promesse MUST être attribuée à son auteur. Un article sans élément stratégique MUST NOT
  avoir une note supérieure à 4 : le système y ramène une note de 5. La même limite vaut pour un sujet, qui a un élément
  stratégique dès qu'un de ses nouveaux articles en a un.
- **FR-038**: Avec chaque élément stratégique, la réponse MUST citer mot pour mot la phrase de l'article qui le prouve. Le
  système MUST vérifier que cette phrase figure dans le texte transmis, puis la jeter (FR-024). Si elle est introuvable,
  l'article garde sa note et sa fiche, et le journal du run le signale à vérifier.
- **FR-002**: Le système MUST retenir les articles des sujets de note 4 ou plus (FR-028) et archiver les autres. Ce seuil
  est configurable et la note est l'unique critère : aucune décision distincte n'est demandée au LLM.
- **FR-003**: Le système MUST traiter comme un échec toute réponse illisible, vide ou incomplète, c'est-à-dire sans
  réponse valide à un critère, et le journaliser.
- **FR-004**: Les critères, les points, le seuil, les technologies suivies et les consignes de synthèse MUST être
  modifiables sans toucher à la logique du pipeline.

**Synthèse**

- **FR-006**: Après la notation, le système MUST regrouper par un seul appel les articles notés 2 ou plus qui portent sur
  le même événement, à partir de leur titre et de leur fiche. Chaque article MUST appartenir à un seul sujet. Un article
  noté 1 est archivé sans regroupement : même relevée, sa note resterait sous le seuil de 4.
- **FR-042**: Le système MUST relever la note d'un sujet selon le nombre de sources distinctes de ses nouveaux articles :
  +1 à partir de 2 sources, +2 à partir de 4, sans dépasser 5. Deux flux d'un même site comptent pour une seule source.
  Un article sans adresse compte sous le nom de sa source.
- **FR-026**: Le même appel MUST rapprocher ces articles des sujets publiés depuis 14 jours. Un article
  rapproché rejoint le sujet publié ; un sujet publié sans nouvel article retenu MUST NOT réapparaître.
  Un article mis à jour (spec 001, FR-017) qui figure dans un sujet publié MUST y être rattaché par le système, d'après
  son adresse normalisée (spec 001, FR-016) ; ce lien l'emporte sur la réponse du LLM.
- **FR-027**: Le système MUST conserver chaque sujet publié pendant 14 jours après sa dernière parution : dernier
  titre, dernière synthèse obtenue sans sa conséquence déduite, date, et pour chaque article son adresse, sa source, sa
  note, son caractère payant et sa date de publication dans le bulletin. Un sujet publié sans texte garde le titre affiché dans
  le bulletin (spec 003, FR-017). Un article paru depuis plus de 14 jours MUST quitter le sujet. Cette mémoire MUST NOT être
  modifiée par un run qui ne publie pas de bulletin.
- **FR-028**: La note d'un sujet MUST être la plus élevée de ses nouveaux articles, relevée selon FR-042, sans tenir
  compte des anciens.
  Son nombre d'articles MUST inclure les nouveaux et les anciens. Un article mis à jour (spec 001, FR-017) compte une seule
  fois, parmi les nouveaux.
- **FR-029**: Pour un sujet déjà publié, la synthèse MUST recevoir la dernière synthèse publiée et mettre en avant,
  dans le titre et le texte, les éléments nouveaux, à commencer par ce qui est stratégique. Les pages des anciens
  articles ne sont pas relues.
- **FR-025**: Un article absent du regroupement MUST former son propre sujet. Si le regroupement échoue, chaque
  article forme le sien, sans autre rapprochement que celui des articles mis à jour (FR-026), et l'échec est signalé comme partiel, sans compter comme échec des articles.
- **FR-005**: Le système MUST produire, par lots de 10 articles au plus et sans répartir un sujet sur deux lots, une
  synthèse en français par sujet, fondée uniquement sur les fiches ou résumés fournis et sur la
  dernière synthèse publiée du sujet. Le titre MUST énoncer l'élément stratégique du sujet et le texte le développer,
  sans résumer le reste des articles. Sans élément stratégique, le texte est une phrase factuelle. Un run compte 25 lots
  au plus.
- **FR-039**: La synthèse d'un sujet qui a un élément stratégique MUST contenir, séparées du texte, la conséquence
  explicite, si un article l'écrit, et une conséquence déduite par le modèle pour un décideur. La consigne MUST interdire
  à la conséquence déduite tout nom, chiffre ou date absent des fiches. Si les deux sont identiques, le système MUST ne
  garder que l'explicite. La conséquence déduite MUST NOT être conservée ni transmise à un appel ultérieur, pour qu'une
  déduction ne devienne pas un fait.
- **FR-007**: Le système MUST retirer d'une synthèse tout lien absent des articles fournis.
- **FR-008**: Le système MUST signaler comme échec partiel une synthèse coupée par la limite de taille.
- **FR-009**: L'échec de la synthèse d'un lot MUST NOT empêcher celle des autres.
- **FR-010**: Les sujets d'un lot dont la synthèse a échoué MUST être publiés sans texte (spec 003, FR-017) ; leurs
  articles sont alors traités. Seule exception : si toutes les synthèses échouent à cause du service (FR-017), le run est
  en échec (spec 003, FR-008), rien n'est publié et les articles sont notés de nouveau au run suivant (spec 001).
- **FR-011**: Le système MUST limiter la synthèse à 140 nouveaux articles par run, un sujet comptant pour 10 au plus puisque
  son texte n'en utilise pas davantage, en prenant d'abord les
  sujets qui ont un élément stratégique, puis par note décroissante, par nombre d'articles et du plus récent au plus ancien. Cet ordre ne sert qu'à
  choisir les sujets ; celui du bulletin est fixé par la spec 003 (FR-022). Les articles des autres sujets sont
  écartés, journalisés et considérés comme traités.

**Lecture des pages**

- **FR-020**: Avant la notation, le système MUST lire la page de chaque article à noter, en extraire le texte
  principal et le limiter à une longueur réglable, 12 000 caractères par défaut. La notation se fonde sur ce texte. Chaque
  page est lue une seule fois.
- **FR-021**: Si la page ne peut être lue, si son texte est plus court que le résumé du flux, ou si un contrôle indique
  que ce texte n'est probablement pas celui de l'article (menu, liste d'articles liés), le système MUST
  utiliser ce résumé et journaliser la cause. Ce repli n'est pas un échec de l'article ni du run.
- **FR-022**: Le système MUST lire 10 pages au plus en même temps, limiter chacune à 15 secondes et 3 Mo, et n'en
  commencer aucune plus de 8 minutes après le début du run. Au-delà, le repli de FR-021 s'applique.
- **FR-023**: Le système MUST ouvrir uniquement des adresses web publiques, redirections comprises.
- **FR-024**: Le texte des pages MUST NOT être enregistré dans l'état ou les journaux, ni publié dans le flux.

**Dépense et erreurs**

- **FR-012**: Le système MUST borner la taille de chaque réponse et limiter l'attente à 60 secondes par appel.
- **FR-013**: Le système MUST cesser tout appel dès une erreur qui condamne les suivants : crédits épuisés,
  clé refusée, modèle inconnu, configuration invalide. Le refus d'un contenu n'en fait pas partie.
- **FR-043**: Le système MUST additionner le prix de chaque appel du run (spec 004, FR-017) et ne plus en commencer aucun,
  nouvelle tentative comprise, dès que le total atteint un plafond réglable, 1 $ par défaut. Si des appels restaient à
  faire, le run est en échec (spec 003, FR-008). Un prix manquant n'est pas compté : seules les limites en nombre d'appels
  s'appliquent alors.
- **FR-034**: Dans chaque appel de notation, les consignes MUST précéder l'article et être identiques d'un article à l'autre,
  pour que le fournisseur puisse les facturer au tarif réduit des contenus répétés.
- **FR-036**: Le raisonnement préalable du modèle, facturé en sortie, MUST être réglable par rôle, par la seule
  configuration. Par défaut, il est désactivé pour les trois rôles ou, si le modèle ne le permet pas, réglé à son
  niveau le plus bas, pour que chaque appel tienne en 60 secondes (FR-012) et dans sa taille de réponse. Quand il est actif, un
  budget réglable MUST s'ajouter à la taille de la réponse, pour qu'il ne la coupe pas, et leur total MUST être borné. Seul un
  modèle qui accepte un budget de raisonnement en tokens le garantit ; avec les autres, une réponse coupée MUST être signalée
  (FR-003, FR-008).
- **FR-035**: Avant le premier appel payant, le système MUST vérifier sans frais que la clé est acceptée et que le modèle
  de chaque rôle existe. Un refus a le même effet que FR-013. Si la vérification est impossible, le run continue et le
  cas est journalisé.
- **FR-014**: Le système MUST retenter une erreur passagère au plus 2 fois par appel et 20 fois par run, et
  être seul à décider des nouvelles tentatives.
- **FR-019**: Le système MUST mener plusieurs appels de notation ou lots de synthèse en même temps, 10 au plus. Les limites de FR-013,
  FR-014, FR-018 et FR-043 valent pour l'ensemble des appels du run ; les appels déjà en cours peuvent se terminer.
- **FR-017**: Pour la notation comme pour la synthèse, le système MUST distinguer les échecs de contenu (réponse
  illisible, vide ou incomplète, contenu ou demande refusés) de ceux du service (délai, réseau, limite de débit,
  indisponibilité). Un échec de contenu lors d'une notation est propre à l'article (spec 001, FR-009).
- **FR-018**: Le système MUST NOT commencer de notation plus de 20 minutes après le début du run, ni aucun
  appel, nouvelle tentative comprise, après 25 minutes. Les articles non notés sont reportés et journalisés
  (spec 001, FR-011). Une synthèse non lancée compte comme un échec du service.

**Modèles et contenus**

- **FR-015**: Le système MUST permettre de choisir séparément, par la seule configuration, le modèle de chacun des
  trois rôles : notation, regroupement (y compris le rapprochement de FR-026) et synthèse.
- **FR-030**: Le système MUST NOT donner au LLM d'outil ni d'accès au web, aux fichiers ou aux secrets : chaque appel
  reçoit du texte et renvoie du texte.
- **FR-031**: Avant tout appel, le système MUST retirer des contenus transmis, y compris des fiches et des synthèses déjà publiées,
  les caractères invisibles (contrôle, mise en forme, largeur nulle), sauf les sauts de ligne et les tabulations.
- **FR-032**: La résistance à des articles piégés MUST être essayée avec les modèles réels de chaque rôle, avant la mise
  en service puis à chaque changement de modèle. Cet essai est manuel et distinct des tests automatisés.
- **FR-016**: Le système MUST transmettre les contenus de flux, de pages, de fiches et de synthèses déjà publiées comme
  des données délimitées, avec la consigne d'ignorer toute instruction qu'ils contiennent.

### Key Entities

- **Résultat de notation** : exclusion éventuelle, caractère payant, produit attaqué éventuel, réponses aux critères et
  fiche. Le système en tire les points et la note.
- **Technologies suivies** : liste secrète des produits dont une faille est toujours publiée, avec leurs autres noms
  (FR-041).
- **Élément stratégique** : partie d'un article utile à un décideur, selon FR-037 ; absent de certains articles.
- **Fiche** : élément stratégique, conséquence explicite et faits d'un article, écrits pendant sa notation ;
  matière du regroupement et de la synthèse, remplacée par le résumé du flux si elle manque.
- **Contenu d'article** : texte de la page ou, à défaut, résumé du flux ; n'existe que pendant le run.
- **Sujet** : un ou plusieurs articles sur le même événement, dont au moins un nouveau ; note et nombre d'articles
  selon FR-028 et FR-042.
- **Sujet publié** : dernière parution d'un sujet, conservée 14 jours (FR-027).
- **Synthèse** : titre, texte, conséquence explicite et conséquence déduite d'un sujet, indicateur d'échec partiel.
- **Rôle LLM** : notation, regroupement ou synthèse, associé par la configuration à un modèle et à un réglage de
  raisonnement (FR-036).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Aucun run ne dépasse 446 appels, quels que soient le volume et les erreurs, ni 1 $, hors appels déjà en cours
  quand ce montant est atteint.
- **SC-002**: En cas de crédits épuisés, au plus 10 appels sont refusés avant l'arrêt.
- **SC-003**: 100 % des réponses invalides sont comptées comme échecs et aucune comme rejet.
- **SC-004**: Pendant l'essai, au moins 90 % des événements couverts par plusieurs articles dans un même bulletin
  n'y ont qu'une entrée.
- **SC-006**: Pendant l'essai, au moins 80 % des articles notés le sont à partir de leur page.
- **SC-005**: Aucun lien publié dans une synthèse n'est absent des articles fournis.
- **SC-007**: Pendant l'essai, sur 30 entrées tirées au hasard, le propriétaire juge dans au moins 80 % des cas que
  l'élément stratégique est le bon, ou que l'article n'en contient pas.
- **SC-008**: Sur les 105 articles du jeu de référence sans produit attaqué d'après ses fiches, le modèle de notation prend la même décision que le propriétaire,
  note de 4 ou plus ou non, dans au moins 75 % des cas, soit 79. La mesure est refaite à chaque changement de modèle, de consigne
  de notation ou de points.

## Assumptions

- Le public visé est repris de `veille`. Sa grille est remplacée par des critères et des points, réglés sur les notes du
  propriétaire ; la méthode, les résultats et les limites sont dans `docs/jeu-reference/systeme-notation.md`.
- Le seuil de 75 % de SC-008 tient compte de ces résultats, mesurés sur les 132 articles : 83 % avec des critères remplis par Claude, 58 % pour `veille`,
  et environ 90 % pour le propriétaire comparé à lui-même.
- SC-008 a été restreint à 105 articles après lecture des résultats. Avec le même modèle et la même consigne, les deux mesures du
  2026-12-30 y donnent 78 puis 83 : le seuil est tout juste franchi, et une nouvelle mesure peut repasser dessous.
- SC-008 ne vérifie plus les notes des failles de produits. Limite acceptée : seuls les tests et l'essai les contrôlent.
- SC-008 n'est pas vérifié sur des articles nouveaux. Limite acceptée : les points et la consigne ont été réglés sur ces
  mêmes articles, donc l'accord mesuré est un peu optimiste.
- Volume attendu : environ deux fois plus d'articles qu'avec `veille` au même seuil, soit 75 par jour de semaine au lieu
  de 37. Estimation d'après le jeu de référence, où le propriétaire en garderait lui-même presque autant.
- Le relèvement de FR-042 n'a pu être réglé que sur 14 événements, dont aucun d'un produit non suivi repris par 4 sources.
- Un seul fournisseur LLM (constitution, II) ; la notation commence avec Mistral 5 Nano (choix du propriétaire,
  2026-12-30, d'après `docs/jeu-reference/comparaison-modeles.md`) et la synthèse avec le modèle de `veille`. Le
  regroupement commence avec le même modèle que la notation ; le propriétaire en choisira un autre après des essais.
- Mistral 5 Nano raisonne toujours et n'a qu'un fournisseur. Son prix profite d'une remise de 50 % sans date de fin annoncée.
- Si SC-004 n'est pas atteint, on ajuste d'abord la consigne de regroupement, puis on change son modèle.
- Le regroupement précède la sélection, car le nombre de sources peut faire paraître un sujet. Il porte sur environ 70 %
  des articles notés, au lieu des seuls articles notés 4 ou 5.
- Sans catégories, le regroupement est une étape à part : tous les articles retenus ne tiennent pas dans un seul
  appel de synthèse, et des lots formés au hasard sépareraient les articles d'un même événement.
- L'extraction du texte utilise trafilatura (choix du propriétaire, 2026-12-21). Lors d'un test sur le digest de
  `veille` du même jour, 43 pages sur 46 ont été ouvertes et toutes ont donné un texte exploitable, environ 40
  fois plus court que la page.
- Lire toutes les pages avant la notation est rapide et gratuit : le 2026-12-22, 141 des 143 articles parus en 24 heures
  ont donné un texte exploitable, en 5 secondes depuis un poste personnel. Le résumé du flux, lui, compte 255 caractères
  en médiane et moins de 200 pour un article sur trois. Le temps de lecture depuis GitHub reste à mesurer.
- L'élément stratégique est extrait pendant la notation, seul appel qui lit le texte de l'article. Ce que la fiche omet
  manque à la synthèse. Si SC-007 n'est pas atteint, on ajuste d'abord la consigne de notation, puis on change son modèle.
- Le contrôle de FR-038 prouve que la phrase citée existe, pas que l'élément stratégique est le bon : seul SC-007 le mesure.
- La limite de 12 000 caractères remplace celle de 6 000, que dépassaient 30 textes sur 141 le 2026-12-22. L'élément
  stratégique peut se trouver n'importe où : entre 9 % et 86 % du texte dans les exemples de
  `docs/jeu-reference/exemples-strategiques.md`, qui fixent aussi le format attendu.
- Dépense estimée : environ 3,43 $ par mois avec Mistral 5 Nano (`docs/jeu-reference/comparaison-modeles.md`), surtout à
  cause du volume attendu.
- **Hors périmètre** : pages exigeant une connexion ou un navigateur, classement par
  thème ou catégorie, apprentissage des préférences, notation par lots.
- **Dépendances** : la spec 001 fournit les articles ; la spec 003 publie et fixe le résultat du run.
