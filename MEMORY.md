# Travaux en cours et questions ouvertes

Selon la constitution, ce fichier ne contient que les travaux en cours et les questions ouvertes. Une décision prise
rejoint sa spec, et son historique rejoint `CHANGELOG.md`.

## En cours

- **Jeu de référence** : 132 fiches d'articles et 16 fiches d'événements à noter par le propriétaire
  (`docs/jeu-reference/fiches.csv`), sur la page de notation hébergée sur claude.ai. Ensuite : reporter les notes dans les
  CSV, régler les points proposés dans `docs/jeu-reference/systeme-notation.md`, puis comparer à `veille`.
- **Refonte de la notation** : remplacer la grille de 1 à 5 par des signaux pondérés à la manière d'un anti-spam. Le
  modèle repère des exclusions et des signaux, le code les pèse. Les sujets reçoivent un bonus de couverture selon le
  nombre de sources distinctes, et le seuil s'applique au sujet. Les poids sont à régler sur le jeu de référence avant
  de modifier la spec 002.
  - Les signaux partent des quatre types d'élément stratégique (spec 002, FR-037).
  - Les poids envisagés favorisaient trop la gravité technique. Sur les 79 premières notes, PaperCut, activement
    exploité, a 3, alors que des mouvements d'acteurs ont 5. À confirmer quand les 132 notes seront données.

  Décisions du propriétaire (2026-12-29), à reporter dans les specs une fois les points réglés :
  - le jeu de référence est noté de 1 à 5 sur des fiches (titre, résumé stratégique, conséquences explicite et
    déduite) et non plus sur les articles ; les notes déjà données sont gardées et affichées pour comparaison ;
  - le modèle répond à des critères précis, le code additionne des points et en tire la note ;
  - un article payant est gardé avec la mention « payant » si l'essentiel est lisible, sinon exclu et journalisé ;
  - une faille ou un incident compte s'il touche une entreprise type ou une technologie suivie (`technologies.txt`).

  Décisions ouvertes :
  - passage à un dépôt privé, voulu pour protéger la liste des technologies : vérifier d'abord ce que l'abonnement
    GitHub permet pour Pages et les minutes d'Actions ;
  - le bonus de couverture ne compte-t-il que les nouveaux articles ? (recommandé : oui) ;
  - les articles exclus figurent-ils dans le journal avec leur motif ? (recommandé : oui) ;
  - la justesse de l'élément stratégique (spec 002, SC-007) devient-elle une condition de la bascule (spec 004, FR-013) ?
    (recommandé : oui).
- **Grille actuelle**, en attendant la refonte : appliquer les recommandations R1 à R8 de l'audit du 2026-12-25.
  - R1 : vérifier les exclusions avant de chercher la note la plus haute.
  - R2 : réserver la note 5 aux signaux vérifiables qui demandent une action.
  - R3 : remonter en note 4 les retours d'expérience et l'open source utile.
  - R4 : préciser les critères IA.
  - R5 : noter l'événement, pas le ton de l'article.
  - R6 : constituer le jeu de référence (fait, fiches à noter).
  - R7 : ajouter à la spec 002 un critère d'accord avec le jeu de référence, et en faire une condition de la bascule.
  - R8 : écrire la grille complète dans `docs/notes-plan.md`.

## Backlog

### Spec 005 — Retour de lecture (après la bascule)

Faire profiter la notation de l'avis du lecteur, sans compter les clics.

Les clics sont écartés pour cinq raisons :
- un digest réussi évite justement d'ouvrir l'article ;
- le clic dépend de la position et du titre, ce qui crée une boucle ;
- risque de bulle : on ne verrait plus ce qu'on doit savoir sans le lire ;
- trop peu de données pour un seul lecteur ;
- impossible sans serveur (principe I).

Approche retenue :
- **Avis explicite** sous chaque entrée du bulletin : « Plus de ce genre », « Moins », « Suivre cet événement ». Chaque
  lien ouvre une issue GitHub déjà remplie, dans un dépôt privé pour ne pas exposer les habitudes de lecture. Le run
  suivant lit ces issues.
- **Usage des avis** : ils enrichissent le jeu de référence. Les poids ne changent pas tout seuls : on rejoue le jeu
  enrichi, et le propriétaire valide chaque nouveau réglage. La notation reste déterministe et lisible dans le journal.
- **Suivre un événement** : les suites d'un événement suivi reçoivent un bonus pendant 14 jours, en s'appuyant sur la
  mémoire des sujets publiés (spec 002, FR-027).

Prérequis : la notation par signaux pondérés et le jeu de référence en service.
