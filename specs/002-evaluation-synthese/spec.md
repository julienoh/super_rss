# Feature Specification: Évaluation et synthèse par LLM

**Feature Branch**: `002-evaluation-synthese`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Noter chaque article de 1 à 5, garder les scores de 3 et plus, regrouper les articles d'un même
événement, puis rédiger une synthèse par sujet, avec une dépense bornée.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ne garder que les articles utiles (Priority: P1)

Le lecteur, responsable sécurité ou technique, ne voit que les articles qui méritent son attention.

**Why this priority**: le tri est la raison d'être du projet.

**Independent Test**: évaluer un lot d'articles avec des réponses simulées de score 1 à 5, et vérifier
lesquels sont retenus, archivés ou en échec.

**Acceptance Scenarios**:

1. **Given** un article évalué, **When** son score est de 3, 4 ou 5, **Then** il est retenu pour la
   synthèse.
2. **Given** un article évalué, **When** son score est de 1 ou 2, **Then** il est archivé.
3. **Given** une réponse illisible ou un score hors de 1 à 5, **When** elle est reçue, **Then**
   l'évaluation compte comme un échec, jamais comme un rejet.

---

### User Story 2 - Lire une synthèse sans répétition (Priority: P1)

Le lecteur trouve l'essentiel en français, sujet par sujet. Un événement couvert par plusieurs sources
y apparaît une seule fois.

**Why this priority**: la synthèse est ce que le lecteur lit réellement.

**Independent Test**: fournir trois articles sur le même événement et deux sur d'autres sujets, puis
vérifier que la synthèse contient trois entrées et que la première cite ses trois sources.

**Acceptance Scenarios**:

1. **Given** des articles retenus, **When** la synthèse est produite, **Then** chaque sujet a son titre et son
   texte en français, avec un lien vers chaque source.
2. **Given** plusieurs articles sur le même événement, quelles que soient leurs sources, **When** la synthèse est
   produite, **Then** ils forment un seul sujet qui cite chaque source.
3. **Given** 200 articles retenus, **When** la synthèse est produite, **Then** elle porte sur 140 articles au
   plus, en commençant par les sujets les mieux notés, et les autres sont journalisés.
4. **Given** un article retenu dont la page est lisible, **When** la synthèse est produite, **Then** elle
   s'appuie sur le texte de la page, sans menus ni publicités, et non sur le seul résumé du flux.
5. **Given** un article retenu dont la page est bloquée, trop lente ou sans texte, **When** la synthèse est
   produite, **Then** elle s'appuie sur le résumé du flux et le repli est journalisé avec sa cause.
6. **Given** un lot de sujets dont la synthèse échoue, **When** le run se poursuit, **Then** les autres lots sont
   synthétisés.
7. **Given** un regroupement en échec, **When** le run se poursuit, **Then** chaque article forme son propre sujet
   et le run est signalé en échec partiel.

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
   pas 400 évaluations, 1 regroupement, 14 synthèses et 20 nouvelles tentatives.
4. **Given** un service lent, **When** le run dure depuis 20 minutes, **Then** les articles non évalués sont
   reportés et les articles déjà retenus sont synthétisés.

---

### User Story 4 - Ajuster les critères et les modèles (Priority: P2)

Le mainteneur affine la sélection ou change de modèle sans toucher à la logique du pipeline.

**Why this priority**: les modèles évoluent vite et les critères s'affinent à l'usage.

**Independent Test**: changer le modèle de filtrage puis un critère, et vérifier que seuls la
configuration et le prompt ont été modifiés.

**Acceptance Scenarios**:

1. **Given** un autre modèle disponible, **When** la configuration est changée, **Then** le pipeline
   l'utilise sans autre modification.
2. **Given** un critère modifié dans le prompt de notation, **When** le run suivant s'exécute, **Then** il
   s'applique sans autre modification.
3. **Given** deux modèles différents pour le filtrage et la synthèse, **When** un run s'exécute, **Then**
   chaque rôle utilise le sien.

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

### Edge Cases

- **Thème inconnu ou absent** : l'article reçoit le thème « autre » ; l'évaluation reste valide.
- **Article sans résumé** : il est évalué sur son titre et sa source.
- **Page réservée aux abonnés** : le texte visible est utilisé, même partiel.
- **Page illisible et article sans résumé** : l'article est transmis à la synthèse avec son seul titre.
- **Réponse vide** : elle compte comme un échec, sans nouvelle tentative pendant ce run.
- **Contenu refusé par la modération** : seul l'article concerné est en échec ; les appels continuent.
- **Modèle inconnu ou configuration invalide** : même traitement que des crédits épuisés.
- **Synthèse coupée par la limite de taille** : elle est publiée et signalée comme échec partiel ;
  les sujets manquants y figurent sans texte (spec 003, FR-017).
- **Regroupement imparfait** : un doublon peut subsister ; aucun article ne disparaît, car un article non classé
  forme son propre sujet.
- **Aucun article retenu** : aucune synthèse n'est demandée.
- **Un seul article retenu** : aucun regroupement n'est demandé.
- **Sujet de plus de 20 articles** : son texte se fonde sur les 20 mieux notés, mais tous sont cités.

## Requirements *(mandatory)*

### Functional Requirements

**Évaluation**

- **FR-001**: Le système MUST attribuer à chaque article un score entier de 1 à 5, un à trois thèmes d'une
  liste fixée et une raison de 300 caractères au plus.
- **FR-002**: Le système MUST retenir les articles de score 3 ou plus et archiver les autres. Ce seuil est
  configurable et le score est l'unique critère : aucune décision distincte n'est demandée au LLM.
- **FR-003**: Le système MUST traiter comme un échec toute réponse illisible, vide ou au score invalide, et
  le journaliser.
- **FR-004**: Le système MUST garder les critères de notation et les consignes de synthèse séparés de la
  logique du pipeline.

**Synthèse**

- **FR-006**: Avant la synthèse, le système MUST regrouper par un seul appel les articles retenus qui portent sur
  le même événement, à partir de leur titre et du résumé du flux. Chaque article MUST appartenir à un seul sujet.
- **FR-025**: Un article absent du regroupement MUST former son propre sujet. Si le regroupement échoue, chaque
  article forme le sien et l'échec est signalé comme partiel, sans compter comme échec des articles.
- **FR-005**: Le système MUST produire, par lots de 20 articles au plus et sans répartir un sujet sur deux lots, une
  synthèse en français par sujet, fondée uniquement sur les articles fournis. Un run compte 14 lots au plus.
- **FR-007**: Le système MUST retirer d'une synthèse tout lien absent des articles fournis.
- **FR-008**: Le système MUST signaler comme échec partiel une synthèse coupée par la limite de taille.
- **FR-009**: L'échec de la synthèse d'un lot MUST NOT empêcher celle des autres.
- **FR-010**: Un article dont la synthèse a échoué MUST NOT être marqué comme traité ; il est réévalué au run
  suivant, dans les conditions de la spec 001.
- **FR-011**: Le système MUST limiter la synthèse à 140 articles par run, en prenant les sujets par note
  décroissante, puis par nombre d'articles, puis du plus récent au plus ancien. Les articles des autres sujets sont
  écartés, journalisés et considérés comme traités.

**Lecture des pages**

- **FR-020**: Le système MUST lire la page de chaque article fourni à une synthèse, et seulement de ceux-là, en
  extraire le texte principal et le limiter à 6 000 caractères. La notation, elle, se fonde sur le flux.
- **FR-021**: Si la page ne peut être lue, ou si son texte est plus court que le résumé du flux, le système MUST
  utiliser ce résumé et journaliser la cause. Ce repli n'est pas un échec de l'article ni du run.
- **FR-022**: Le système MUST lire 10 pages au plus en même temps, limiter chacune à 15 secondes et 3 Mo, et n'en
  commencer aucune plus de 22 minutes après le début du run.
- **FR-023**: Le système MUST ouvrir uniquement des adresses web publiques, redirections comprises.
- **FR-024**: Le texte des pages MUST NOT être enregistré dans l'état ou les journaux, ni publié dans le flux.

**Dépense et erreurs**

- **FR-012**: Le système MUST borner la taille de chaque réponse et limiter l'attente à 60 secondes par appel.
- **FR-013**: Le système MUST cesser tout appel dès une erreur qui condamne les suivants : crédits épuisés,
  clé refusée, modèle inconnu, configuration invalide. Le refus d'un contenu n'en fait pas partie.
- **FR-014**: Le système MUST retenter une erreur passagère au plus 2 fois par appel et 20 fois par run, et
  être seul à décider des nouvelles tentatives.
- **FR-019**: Le système MUST mener plusieurs évaluations ou synthèses en même temps, 10 au plus. Les limites de FR-013,
  FR-014 et FR-018 valent pour l'ensemble des appels du run ; les appels déjà en cours peuvent se terminer.
- **FR-017**: Le système MUST distinguer les échecs propres à un article (réponse illisible, vide ou au score
  invalide, contenu ou demande refusés) de ceux du service (délai, réseau, limite de débit, indisponibilité). Une
  synthèse vide ou refusée est un échec propre à chacun des articles fournis.
- **FR-018**: Le système MUST NOT commencer d'évaluation plus de 20 minutes après le début du run, ni aucun
  appel, nouvelle tentative comprise, après 25 minutes. Les articles non évalués sont reportés et journalisés
  (spec 001, FR-011). Une synthèse non lancée compte comme une synthèse en échec, sans augmenter le compteur
  d'échecs de ses articles.

**Modèles et contenus**

- **FR-015**: Le système MUST permettre de choisir le modèle de filtrage et celui de synthèse par la seule
  configuration.
- **FR-016**: Le système MUST transmettre les contenus de flux et de pages comme des données délimitées, avec la consigne
  d'ignorer toute instruction qu'ils contiennent.

### Key Entities

- **Évaluation** : score, thèmes et raison attachés à un article.
- **Contenu d'article** : texte de la page ou, à défaut, résumé du flux ; n'existe que pendant le run.
- **Sujet** : un ou plusieurs articles sur le même événement ; sa note est la plus élevée de ses articles.
- **Synthèse** : titre et texte d'un sujet, indicateur d'échec partiel.
- **Rôle LLM** : filtrage ou synthèse, associé à un modèle par la configuration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Aucun run ne dépasse 435 appels, quels que soient le volume et les erreurs.
- **SC-002**: En cas de crédits épuisés, au plus 10 appels sont refusés avant l'arrêt.
- **SC-003**: 100 % des réponses invalides sont comptées comme échecs et aucune comme rejet.
- **SC-004**: Sur l'ensemble des bulletins de l'essai, au moins 90 % des événements couverts par plusieurs
  articles n'y ont qu'une entrée.
- **SC-006**: Pendant l'essai, au moins 80 % des articles synthétisés le sont à partir de leur page.
- **SC-005**: Aucun lien publié dans une synthèse n'est absent des articles fournis.

## Assumptions

- La grille de notation, les 9 thèmes et le public visé sont repris de `veille`, sans la partie
  « décision de lecture ».
- Un seul fournisseur LLM (constitution, II) ; les modèles de départ sont ceux de `veille`.
- Réévaluer un article après l'échec de sa synthèse coûte un appel de filtrage, jugé négligeable.
- Si SC-004 n'est pas atteint, on ajuste d'abord la consigne de regroupement.
- Sans catégories, le regroupement est une étape à part : tous les articles retenus ne tiennent pas dans un seul
  appel de synthèse, et des lots formés au hasard sépareraient les articles d'un même événement.
- L'extraction du texte utilise trafilatura (choix du propriétaire, 2026-12-21). Lors d'un test sur le digest de
  `veille` du même jour, 43 pages sur 46 ont été ouvertes et toutes ont donné un texte exploitable, environ 40
  fois plus court que la page.
- **Hors périmètre** : pages exigeant une connexion ou un navigateur, classement par
  thème ou catégorie, mémoire des sujets, apprentissage des préférences, évaluations par lots.
- **Dépendances** : la spec 001 fournit les articles ; la spec 003 publie et fixe le résultat du run.
