# Journal des changements

Historique des changements du projet et des amendements de la
[constitution](.specify/memory/constitution.md), du plus récent au plus ancien.

## Non publié

### 2026-12-31 — Exploitation et audit codés

- **Run complet** : `run.py` enchaîne toutes les étapes, enregistre le résultat même en échec, et reconnaît un créneau en trop (spec 004).
- **Audit** : `audit.py` écrit un journal public par run et la liste des runs, purgés après 30 jours (spec 004).
- **GitHub Actions** : `tests.yml` lance les tests à chaque push, `digest.yml` produit et met en ligne le digest. Reste l'essai réel.
- **Tests et réglages** : les tests utilisent leurs propres valeurs (`tests/reglages_figes.py`). Changer un réglage ou l'adresse du site ne les
  fait plus échouer, donc ne bloque plus le digest.
- **Nouvelles tentatives** : leur message nomme l'article concerné, ou le nombre d'articles d'un regroupement ou d'un lot.
- **Réponses coupées** : chaque appel au LLM garde cette information, pour le journal.

### 2026-12-31 — Plan de l'exploitation

- **Plan** : quatrième et dernier plan écrit, pour la spec 004 (`specs/004-exploitation-bascule/plan.md`).
- **Notes techniques** : `docs/notes-plan.md` est supprimé, car ses décisions sont désormais dans les quatre `research.md`.
- **Enchaînement d'un run** : il est décrit à un seul endroit, dans les contrats de la spec 004. La clôture de l'état précède désormais le
  bulletin, pour que le journal liste les articles abandonnés.

### 2026-12-30 — Publication et alertes codées

- **Résultat du run** : `resultat.py` donne à chaque run l'un des cinq résultats, avec la cause d'un échec et l'action attendue (spec 003).
- **Bulletin et alertes** : `publication.py` compose le bulletin, suit les pannes et les silences, et écrit le flux RSS (spec 003).
  Essais réussis dans NetNewsWire et avec le validateur du W3C.

### 2026-12-30 — Plan de la publication

- **Plan** : troisième plan écrit, pour la spec 003 (`specs/003-publication-alertes/plan.md`). Les notes techniques de
  `docs/notes-plan.md` sur la publication rejoignent ses documents.
- **Dépendances** : `feedgen` n'est pas ajouté ; la bibliothèque standard suffit pour écrire le flux.
- **Silence** : une journée sans aucun run compte comme une journée sans bulletin (spec 003, FR-025).

### 2026-12-30 — Réglages après les essais

- **Sécurité** : l'adresse interne d'Azure est refusée aussi sous sa forme IPv6, et d'autres caractères invisibles sont retirés des
  contenus transmis au LLM (spec 002, FR-023 et FR-031).
- **Synthèse** : des lots de 10 articles au plus au lieu de 20, car un lot de 20 sujets a dépassé 60 secondes lors des essais. Un run
  compte 25 lots et 446 appels au plus, au lieu de 14 et 435. Le texte d'un sujet se fonde sur ses 10 articles les mieux notés, et
  un sujet compte pour 10 au plus dans le plafond de 140 (spec 002, FR-005, FR-011 et SC-001).
- **Regroupement** : son raisonnement passe au minimum, car il a pris toute la taille de la réponse lors d'un essai (spec 002, FR-036).
  Sa consigne sépare désormais une attaque et les mesures politiques qui la suivent, car un groupe de l'essai suivant les mêlait.
- **Synthèse** : sa consigne interdit d'attribuer à une victime la cause ou le prestataire d'une autre, et d'écrire une fonction ou un
  éditeur absent des fiches, car trois synthèses de l'essai suivant étaient fausses.
- **Notation** : sa consigne demande d'écrire dans les faits si les attaques de plusieurs victimes sont liées ou distinctes, car une
  synthèse reliait encore deux attaques distinctes.
- **Taille du regroupement** : sa réponse passe de 10 000 à 16 000 tokens au plus, car 110 articles en ont pris 9 433.
- **Mesure du regroupement** : `mesure.py --groupes` compare les groupes du modèle aux réponses du propriétaire sur les événements du jeu
  de référence.
- **Accord avec le propriétaire** : il se mesure sur les 105 articles de référence sans produit attaqué, au lieu de 132, car la liste
  des technologies fixe la note des autres. Le seuil reste de 75 % (spec 002, SC-008).

### 2026-12-30 — Notation et synthèse codées

- **Notation et synthèse** : lecture des pages (`pages.py`), appels au LLM (`llm.py`), notes (`notation.py`), regroupement, synthèse et
  mémoire des sujets (`sujets.py`), avec leurs tests (spec 002). Les essais avec les vrais modèles restent à faire.
- **Consignes** : elles passent de `docs/notes-plan.md` à `prompts/`, sans changement de texte.
- **Mesure de la notation** : `mesure.py` utilise le code du pipeline et, par défaut, le modèle réglé dans `reglages.py` ; les
  limites d'un run s'y appliquent, dont 60 secondes par appel et 1 $.
- **Articles piégés** : `docs/jeu-reference/pieges.json` contient cinq articles fictifs et leur version saine (spec 002, FR-032).

### 2026-12-30 — Plan de la notation

- **Plan** : deuxième plan écrit, pour la spec 002 (`specs/002-evaluation-synthese/plan.md`). Les notes techniques de
  `docs/notes-plan.md` rejoignent `research.md` ; seul le texte des consignes y reste jusqu'à la création de `prompts/`.
- **Synthèse** : elle ne raisonne pas au départ, pour qu'un lot tienne en 60 secondes. Un raisonnement trop long peut couper une
  réponse avec certains modèles : la coupure est alors signalée (spec 002, FR-036).
- **Plafond de 140 articles** : un sujet y compte pour 20 au plus, pour ne pas écarter le plus gros événement du jour (spec 002,
  FR-011).
- **Articles payants** : la mention est conservée pour les articles déjà parus (spec 002, FR-027).

### 2026-12-30 — Clarification de la notation

- **Modèle de notation** : Mistral 5 Nano remplace le modèle de `veille`, qui n'atteignait pas le seuil d'accord ; il sert
  aussi au regroupement au départ (spec 002, FR-036 et hypothèses).
- **Articles mis à jour** : un article déjà publié rejoint son sujet d'après son adresse, sans passer par le LLM (spec 002,
  FR-026).

### 2026-12-30 — Collecte codée

- **Collecte** : premier code du projet (`collecte.py`, `etat.py`, `reglages.py`), avec ses tests (spec 001).
- **Sources** : `sources.opml` contient les 41 sources de départ.

### 2026-12-30 — Plan de la collecte

- **Plan** : premier plan écrit, pour la spec 001 (`specs/001-collecte-sources/plan.md`).
- **Sources** : AI News, qui refuse la lecture automatique, est retiré ; la liste de départ en compte 41. VentureBeat la
  refuse aussi, mais reste (spec 001).
- **Dates futures** : un article daté après le run est traité comme un article sans date, donc classé en dernier (spec 001,
  FR-010).
- **Articles mis à jour** : un article déjà traité revient à chaque changement de son titre ou de son résumé, comme les
  alertes « [Màj] » de CERT-FR (spec 001, FR-017).
- **Reprise après une panne** : la collecte d'une source repart de 72 heures avant sa dernière lecture réussie, et non plus de
  cette lecture, qui faisait perdre les articles datés d'avant leur parution (spec 001, FR-004).
- **Fichier de sources** : une adresse corrigée repart sur 72 heures ; une source mal saisie est ignorée et signalée au pied
  du bulletin, sans bloquer le digest (specs 001, FR-001, et 003, FR-006).

### 2026-12-30 — Clarification des quatre specs

- **Technologies suivies** : la liste passe dans un secret GitHub, et le dépôt reste public. Le journal n'en montre que le
  nombre. Une liste absente ou vide met le run en échec (spec 002, FR-041 ; specs 003 et 004).
- **Sources en erreur** : un run sans article retenu, avec plus de la moitié des sources en erreur, est en échec au lieu de
  « rien de pertinent » ou « rien de nouveau » (spec 003, FR-008).
- **Dépense** : les appels cessent à 1 $ par run, et le run est en échec s'il en restait à faire (spec 002, FR-043).
- **Bascule** : l'accord de 75 % sur le jeu de référence suffit, sans vérification sur des articles nouveaux. La justesse de
  l'élément stratégique est mesurée sans être une condition. Un échec dû à des sources inaccessibles ne compte pas
  (spec 002, SC-008 ; spec 004, FR-013).
- **Correction** : les articles exclus comptent comme traités dans la spec 001 aussi (FR-007).
- **Mesure des modèles** : premiers essais sur le jeu de référence et consigne de notation resserrée
  (`docs/jeu-reference/comparaison-modeles.md`). `mesure.py` lit les technologies suivies dans une variable
  d'environnement.

### 2026-12-29 — Note calculée par points

- **Notation** : le LLM ne donne plus de note, il répond à des critères. Le système additionne les points et en tire la
  note (spec 002, FR-001). Le détail du calcul remplace la raison dans le journal (spec 004, FR-008).
- **Failles de produits** : 5 si le produit est dans `technologies.txt`, sinon 2, quelle que soit la gravité (spec 002,
  FR-041).
- **Plusieurs sources** : la note du sujet monte de 1 à partir de 2 sources, de 2 à partir de 4. Le regroupement a donc lieu
  avant la sélection (spec 002, FR-006 et FR-042).
- **Articles exclus** : hors périmètre, ou payants dont l'essentiel n'est pas lisible. Les autres payants portent la mention
  « (payant) » (spec 002, FR-040 ; spec 003, FR-027).
- **Bascule** : le modèle doit prendre la même décision que le propriétaire sur au moins 75 % du jeu de référence (spec 002,
  SC-008 ; spec 004, FR-013).
- **Réglage** : la règle est d'accord avec le propriétaire pour 109 articles sur 132, contre 77 pour `veille`
  (`docs/jeu-reference/systeme-notation.md`). Ses notes, 98 sur les articles, 132 sur les fiches et 16 sur les événements,
  sont reportées dans le jeu.
- **Coût estimé** : 2,40 à 2,85 $ par mois, au lieu de 1,65 à 2,10 $, car environ deux fois plus d'articles sont retenus.

### 2026-12-29 — Notation sur fiche et système de points proposé

- **Jeu de référence** : le propriétaire note désormais 148 fiches (132 articles et 16 événements) au format du bulletin, et
  non plus les articles (`docs/jeu-reference/fiches.csv`). Ses 98 notes sur les articles sont conservées pour comparaison.
- **Système de notation proposé** : l'IA répond à des critères, le code additionne des points et en tire la note
  (`docs/jeu-reference/systeme-notation.md`). Les specs ne changent pas avant le réglage des points et la validation du
  propriétaire.
- **Technologies suivies** : la liste `technologies.txt` sera ajoutée après relecture par le propriétaire.

### 2026-12-28 — Partie stratégique au lieu d'un résumé

- **But** : le propriétaire ne veut pas un résumé des articles, mais la seule partie utile à un décideur : obligation ou
  échéance, risque pour l'entreprise, mouvement d'acteur, chiffre ou retour d'expérience (spec 002, FR-037).
- **Notation** : le même appel extrait d'abord cette partie, avec la phrase de l'article qui la prouve, puis donne la note.
  Le code vérifie que la phrase existe (spec 002, FR-033 et FR-038).
- **Bulletin** : le titre énonce l'élément stratégique ; le clic affiche un résumé stratégique, la « Conséquence explicite »
  si l'article l'écrit, puis la « Conséquence déduite IA » (spec 002, FR-039 ; spec 003, FR-005 et FR-026).
- **Articles sans élément stratégique** : note de 4 au plus et fin de liste (spec 003, FR-022).
- **Texte lu** : 12 000 caractères par défaut au lieu de 6 000 (spec 002, FR-020).
- **Coût estimé** : 1,65 à 2,10 $ par mois, au lieu de 1,00 à 1,30 $. Le nombre d'appels ne change pas.
- **Exemples** : dix entrées au format visé, tirées du jeu de référence (`docs/jeu-reference/exemples-strategiques.md`).

### 2026-12-26 — Échantillon aléatoire du jeu de référence

- **Jeu de référence** : 40 articles tirés au hasard (R93 à R132) s'ajoutent aux 92 cas difficiles, choisis pour leur
  intérêt de test et donc plus favorables que les flux réels. Les cas difficiles servent à régler la notation,
  l'échantillon aléatoire à mesurer sa qualité réelle. Les notes déjà données ne changent pas.

### 2026-12-25 — Jeu de référence de la notation

- **Jeu de référence** : 92 articles parus du 21 au 25 décembre, dont 16 événements couverts par plusieurs sources, à
  noter par le propriétaire pour régler et vérifier la notation (`docs/jeu-reference/`). Les notes de `veille` sont dans
  un fichier séparé, à ne lire qu'après coup.

### 2026-12-25 — Constitution 1.0.2 et vocabulaire de la notation

- **Principe II** : le rôle « filtrage » devient « notation ». Le modèle ne filtre pas : il donne une note, une raison
  et une fiche, et le code applique le seuil (spec 002, FR-002). Le principe est inchangé. Validé par le propriétaire.
- **Vocabulaire** : un seul mot par notion, dans les specs, la constitution, `docs/notes-plan.md` et le README.
  Rôles : notation, regroupement, synthèse. Un appel de notation par article, un appel de regroupement par run, des
  lots de synthèse. La valeur de 1 à 5 est la « note », un article est « noté » ; « évaluation », « score » et
  « filtrage » disparaissent. La clé JSON du prompt devient `"note"` et la constante `NOTE_MIN`.
- **Spec 002** : intitulée « Notation et synthèse par LLM » ; son dossier garde son nom, pour ne pas casser les liens.

### 2026-12-25 — Clarification croisée des quatre specs

- **Sources en erreur** : un run où plus de la moitié des sources sont en erreur, mais pas toutes, est « dégradé » ;
  le pied du bulletin les liste dès le premier jour (spec 003, FR-006 et FR-007).
- **Alerte de silence** : après 2 journées de suite sans bulletin ni échec, une alerte « Aucun bulletin depuis N
  jours » apparaît dans le flux. Elle n'est pas un échec et disparaît au bulletin suivant (spec 003, FR-025).
- **Identité des articles** : fondée sur l'adresse normalisée, sans paramètres de suivi ni fragment, `http` traité
  comme `https` ; le lien publié reste l'original (spec 001, FR-016).
- **Raisonnement des modèles** : réglable par rôle ; désactivé par défaut pour la notation, comportement par défaut
  du modèle pour le regroupement et la synthèse. Actif, son budget est borné et ne peut pas couper la réponse
  (spec 002, FR-036 ; journal, spec 004).
- **Run à la demande** : son bulletin remplace toujours le précédent ; limite acceptée (spec 003).

### 2026-12-22 — Relecture croisée des specs

- **Synthèse refusée ou inexploitable** : les sujets paraissent sans texte, même s'il n'y a qu'un lot. Seule une panne du
  service pour toutes les synthèses met le run en échec. Le compteur d'échecs ne concerne plus que la notation (specs 001
  à 003).
- **Fiche manquante** : remplacée par le résumé du flux, jamais par le texte de la page (spec 002).
- **Fichier de sources illisible** : ajouté aux causes d'échec. Tout run dont les tests ont réussi produit un journal
  (specs 003 et 004).
- **Précisions** : article nouveau dans un seul bulletin, horaire du digest, limite de texte réglable, journal enregistré
  avec le flux, essai des articles piégés exigé avant la bascule.

### 2026-12-22 — Journal de chaque run

- **Journal** : une page par run, lisible sur téléphone et accessible à la fin du bulletin : points à vérifier, articles
  par note, modèles, tokens envoyés, lus dans le cache et reçus, prix facturé de chaque appel, textes coupés avec la
  limite appliquée (spec 004, FR-008). Elle
  remplace le détail de run et le journal des erreurs séparé.
- **Nom du journal** : date, heure et prix total du run, par exemple « 2026-12-22_11h47_0.031-USD » (spec 004, FR-021).
- **Liste des runs** : une ligne par run sur 30 jours, avec le coût cumulé, ouverte par le lien « Tous les journaux » à la
  fin du bulletin (specs 003 et 004).

### 2026-12-22 — Ordre du bulletin

- **Classement** : par jour, du plus récent au plus ancien, puis par note, puis par nombre d'articles, au lieu de la note
  d'abord (spec 003, FR-022). Le plafond de 140 articles continue de garder les sujets les mieux notés (spec 002).

### 2026-12-22 — Pages lues avant la notation

- **Lecture des pages** : placée avant la notation, qui se fonde désormais sur le texte complet de l'article et non sur
  le résumé du flux, souvent réduit à deux phrases (spec 002, FR-020 et FR-022).
- **Fiches** : la notation d'un article retenu produit aussi une fiche de ses faits, sans appel supplémentaire. Le
  regroupement et la synthèse travaillent sur ces fiches, ce qui réduit le texte envoyé au modèle le plus cher (FR-033).
- **Dépense** : consignes identiques placées avant l'article, pour le tarif réduit des contenus répétés, et raisonnement
  du modèle désactivé pour la notation (FR-034). Le détail du run indique les tokens facturés par rôle (spec 004).
- **Contrôle préalable** : la clé et les trois modèles sont vérifiés avant le premier appel payant (FR-035).

### 2026-12-22 — Injection de prompt et extraction des pages

- **Injection de prompt** : aucun outil donné au LLM, caractères invisibles retirés avant chaque appel, et essai avec des
  articles piégés sur les modèles réels, à refaire à chaque changement de modèle (spec 002, FR-030 à FR-032).
- **Extraction** : texte en Markdown, tableaux compris, d'après un essai sur 80 pages. Un texte qui n'est probablement
  pas celui de l'article est remplacé par le résumé du flux (spec 002, FR-021).

### 2026-12-22 — Constitution 1.0.1

- **Principe II** : le rôle « regroupement » rejoint le filtrage et la synthèse, pour que son modèle puisse être choisi
  et essayé séparément (spec 002, FR-015). Le principe est inchangé. Validé par le propriétaire.

### 2026-12-22 — Clarification de l'évaluation et de la synthèse

- **Suivi des événements** : un événement déjà publié depuis 14 jours réapparaît quand un nouvel article le concerne,
  avec un nombre étoilé, « (3*) ». La synthèse met en avant ce qui est nouveau, et une ligne « Déjà paru » donne les
  liens anciens. La note est recalculée d'après les nouveaux articles (specs 002 et 003).
- **Seuil** : seuls les articles notés 4 ou 5 sont retenus, au lieu de 3 et plus.
- **Synthèse en échec** : les sujets paraissent le jour même, sans texte, au lieu d'attendre le run suivant.
- **Thèmes** : supprimés de l'évaluation, qui ne demande plus que la note et sa raison.
- **Modèle de regroupement** : réglable séparément, pour comparer plusieurs modèles ; au départ, le même que pour la
  notation. Le détail du run montre les groupes obtenus (specs 002 et 004).

### 2026-12-22 — Clarification de la collecte

- **Reprise par source** : chaque source reprend à sa dernière lecture réussie si elle date de plus de 72 heures ;
  la panne d'une seule source ne fait plus perdre d'articles (spec 001).
- **Sources** : les deux flux arXiv sont retirés de la liste de départ, qui en compte 42. Ils publient environ
  1 500 articles par jour à la même heure, donc impossibles à trier par date.
- **Source défaillante** : signalée après 3 jours sans lecture réussie, au lieu de 5 runs en erreur, et
  immédiatement si elle n'a jamais pu être lue. Le compteur d'erreurs par source disparaît.

### 2026-12-21 — Suppression des catégories

- **Bulletin** : une seule liste de titres repliés, classée par note puis par nombre d'articles ; un clic affiche la
  synthèse et les sources (spec 003). Vérifié dans NetNewsWire. Les sources n'ont plus de catégorie (spec 001).
- **Regroupement** : une étape distincte réunit les articles d'un même événement, toutes sources confondues, avant
  des synthèses par lots de 20 articles (spec 002).
- **Titres** : le prompt demande un titre précis (qui, quoi, produit ou entreprise), de 90 caractères au plus.
- **Plafonds** : 140 articles synthétisés par run, au lieu de 20 par catégorie ; 435 appels LLM au plus.

### 2026-12-21 — Lecture des pages

- **Synthèse** : fondée sur le texte de la page des articles retenus, extrait avec trafilatura et limité à 6 000
  caractères ; le résumé du flux sert de repli (spec 002). La notation reste fondée sur le flux.
- **Sécurité** : seules les adresses publiques sont ouvertes, et le texte des pages n'est ni enregistré ni publié.
- **Prompt de synthèse** : adapté au contenu des pages, avec une consigne d'exactitude des faits.

### 2026-12-21 — Présentation du bulletin

- **Entrées** : sans puce ni retrait ; la note précède le titre (« 5/5 - Titre »), puis la synthèse commence à la
  ligne. Le titre d'une entrée regroupant plusieurs articles se termine par leur nombre, « (5) ». Classement par note décroissante (spec 003).
- **Liens** : le nom de la source est cliquable et l'adresse n'est pas affichée. Dans une entrée regroupée, la
  note de chaque article précède sa source : « 4/5 ZDNet France » (spec 003).
- **Prompt de synthèse** : version adaptée de celle de `veille`, dans `docs/notes-plan.md`. Regroupement par
  événement, longueur fixée pour les groupes, articles cités par numéro.
- **Explication des scores** : retirée du bulletin, conservée dans le détail du run. Les articles omis par la
  synthèse sont ajoutés à leur section au lieu de figurer dans une annexe (specs 002 et 003).

### 2026-12-21 — Traitement parallèle et digest quotidien

- **Collecte** : jusqu'à 10 sources interrogées en même temps, avec un résultat indépendant de l'ordre des
  réponses (spec 001).
- **Rythme** : un digest par jour, visé pour 12 h heure de Paris, au lieu de trois. Quatre créneaux entre 6 h
  et 12 h compensent les retards de GitHub ; un seul produit le digest (spec 004). Les critères de l'essai sont
  adaptés (specs 002 et 004).
- **Plafond** : 400 articles par run au lieu de 200, soit 427 appels LLM au plus (specs 001 et 002).
- **Évaluation** : jusqu'à 10 évaluations en même temps ; en cas de crédits épuisés, jusqu'à 10 appels peuvent
  être refusés au lieu d'un (spec 002).

### 2026-12-21 — Ratification de la constitution

- Constitution 1.0.0 ratifiée par le propriétaire du dépôt, sans modification des principes.

### 2026-12-21 — Correction des specs avant les plans

- **Plafond** : 200 articles par run partout ; un scénario de la spec 001 en annonçait 300.
- **Article bloquant** : le refus d'un contenu par le LLM n'arrête plus les appels. Un article est abandonné
  après 3 échecs, y compris lors de runs en échec si 5 articles au plus sont en cause. Seuil de départ validé
  par le propriétaire, à réexaminer après l'essai (specs 001 et 002).
- **Durée** : aucune évaluation ne commence après 20 minutes, ni aucun appel LLM après 25 ; les articles
  restants sont reportés (spec 002). Un run où aucun article n'a pu être évalué est en échec (spec 003).
- **Enregistrement** : le flux et l'état sont enregistrés ensemble, avant la mise en ligne (spec 004).
- **Crédits épuisés** : les appels cessent dès le premier refus (spec 002).
- **Limites décrites** : planification arrêtée par GitHub et mise en ligne impossible (spec 004).

### 2026-12-21 — Cadrage

- Constitution 1.0.0 rédigée, en attente de validation.
- Specs 001 à 004 rédigées, à l'état de brouillon.

## Amendements de la constitution

- **1.0.2** (2026-12-25, PATCH) : principe II, rôle « filtrage » renommé « notation ».
- **1.0.1** (2026-12-22, PATCH) : principe II, ajout du rôle « regroupement ».
