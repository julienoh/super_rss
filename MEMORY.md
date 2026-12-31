# Travaux en cours et questions ouvertes

Selon la constitution, ce fichier ne contient que les travaux en cours et les questions ouvertes. Une décision prise
rejoint sa spec, et son historique rejoint `CHANGELOG.md`.

## En cours

- **Technologies suivies** : liste à compléter par le propriétaire et à placer dans un secret GitHub, sans jamais la commiter
  (spec 002, FR-041). Une technologie oubliée donne 2 à ses failles.
- **Attaques distinctes** : vérifier au prochain essai réel qu'une synthèse ne relie plus des attaques distinctes, comme celles de
  Canal+ et de Monoprix (`research.md`, R14).
- **Mise en service** : activer Pages, créer les deux secrets et vérifier les notifications, par le propriétaire
  (`specs/004-exploitation-bascule/quickstart.md`).

## Questions ouvertes

- **Taille du regroupement** : la limite de 16 000 tokens suffit-elle au-delà de 110 articles ? Un run peut en compter 400, et le
  délai de 60 secondes ne permet guère plus (`research.md`, R14).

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

Prérequis : la notation par points et le jeu de référence en service.
