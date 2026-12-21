# Journal des changements

Historique des changements du projet et des amendements de la
[constitution](.specify/memory/constitution.md), du plus récent au plus ancien.

## Non publié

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

Aucun.
