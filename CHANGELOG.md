# Journal des changements

Historique des changements du projet et des amendements de la
[constitution](.specify/memory/constitution.md), du plus récent au plus ancien.

## Non publié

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
