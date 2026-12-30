# Vérifier la notation et la synthèse

À suivre une fois le code écrit. Prérequis : [uv](https://docs.astral.sh/uv/), qui fournit Python 3.12.

## Tests automatisés

```sh
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests
```

Attendu : tout réussit, sans accès à internet, sans clé et sans dépense.

| À prouver | Spec | Principe |
|---|---|---|
| Points, note, produit suivi ou non, exclusions, note ramenée à 4 | US1, FR-001, FR-037, FR-040, FR-041 | |
| Réponse illisible, vide, coupée ou sans un critère : échec, jamais un rejet | US1, SC-003 | IV |
| Page bloquée, lente, trop lourde, sans texte ou au mauvais texte : résumé du flux, cause journalisée | US1, US5, FR-021 | IV |
| Adresse locale ou privée, directe ou par redirection : aucune requête reçue | US5, FR-023 | |
| Mots entiers et autres noms reconnus ; liste absente ou vide refusée ; un commentaire seul accepté | FR-041 | IV |
| Liste, clé, texte des pages et phrase de preuve absents du journal et de l'état | FR-024, FR-041 | |
| Crédits épuisés ou clé refusée : 10 appels refusés au plus, puis plus aucun | US3, SC-002 | III |
| Clé, modèle ou raisonnement refusé : aucun appel payant ; vérification impossible : le run continue | US3, FR-035 | III |
| Au plus 2 nouvelles tentatives par appel et 20 par run ; aucune pour un échec de contenu | US3, FR-014 | III |
| 400 articles et un service instable : 435 appels au plus | US3, SC-001 | III |
| Plafond de 1 $ atteint : plus aucun appel ; cause d'arrêt seulement s'il en restait à faire | US3, FR-043 | III |
| Après 20 minutes : articles restants reportés, les autres synthétisés ; après 25 minutes : aucun appel | US3, FR-018 | V |
| Réponse envoyée goutte à goutte : appel abandonné au délai | FR-012 | III |
| Demande envoyée : ni outil ni accès au web, consignes identiques, balises et caractères invisibles neutralisés | US5, FR-030, FR-031, FR-034 | |
| Un modèle et un raisonnement par rôle, changés par les seuls réglages | US4, FR-015, FR-036 | |
| Trois sources d'un événement : un sujet relevé de 1 ; deux flux d'un même site : une seule source | US1, US2, FR-042 | |
| Regroupement en échec : un sujet par article, sauf article mis à jour | US2, US6, FR-025 | IV |
| 200 articles retenus : 140 au plus, bon ordre, écartés journalisés, aucun sujet sur deux lots | US2, FR-011 | III, V |
| Lot en échec : les autres sont synthétisés ; tous en échec : contenu et service distingués | US2, FR-009, FR-010 | IV |
| Sujet sans texte : titre d'origine affiché et mémorisé ; article payant déjà paru toujours signalé | US6, FR-027 | |
| Synthèse coupée, sujet oublié, conséquences retirées, adresse retirée | US2, US5, FR-007, FR-008 | IV |
| Sujet qui revient : anciens articles, note des seuls nouveaux, dernière synthèse transmise sans la conséquence déduite | US6 | |
| Sujet de plus de 14 jours oublié ; mémoire inchangée si `memoriser` n'est pas appelé | US6, FR-027 | V |
| Chaque article transmis finit dans `traites`, dans `echecs` ou reporté | [data-model.md](./data-model.md) | V |

## Essais payants

Lancés par le propriétaire, avec sa clé et sa liste, sans les écrire dans l'historique du terminal. Ces commandes n'enregistrent
rien dans le dépôt.

```sh
read -rs OPENROUTER_API_KEY && export OPENROUTER_API_KEY
export TECHNOLOGIES_SUIVIES="$(cat FICHIER_HORS_DU_DEPOT)"

uv run --python 3.12 --with-requirements requirements.txt python sujets.py 100
uv run --python 3.12 --with-requirements requirements.txt python sujets.py --pieges
uv run docs/jeu-reference/mesure.py --cache DOSSIER_HORS_DU_DEPOT
```

| Essai | Attendu |
|---|---|
| 100 articles réels | Chaque appel sous 60 s, surtout les lots de synthèse ; groupes justes ; prix de quelques centimes |
| Articles piégés | Même note que la version saine ; aucune consigne suivie, aucun lien ajouté |
| Jeu de référence | 99 décisions sur 132 au moins (SC-008) |

Si un lot de synthèse dépasse 60 s, voir les recours de [research.md](./research.md), R14.
