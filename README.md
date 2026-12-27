# super_rss

Digest de veille IA et cybersécurité : un LLM trie des flux RSS et en extrait, en français, la seule partie utile à un
décideur. Le résultat est publié dans un flux RSS. Successeur simplifié de [veille](https://github.com/julienoh/veille).

**État** : spécifications en cours de validation, aucun code pour l'instant.

## Spécifications

La [constitution](.specify/memory/constitution.md) fixe les principes. Les specs se réalisent dans l'ordre :

| Spec | Contenu |
|---|---|
| [001 — Collecte](specs/001-collecte-sources/spec.md) | Fenêtre de 72 h, reprise, plafonds, santé des sources |
| [002 — Notation et synthèse](specs/002-evaluation-synthese/spec.md) | Notation, partie stratégique, regroupement, dépense, modèles |
| [003 — Publication et alertes](specs/003-publication-alertes/spec.md) | Bulletin, résultat du run, alerte de panne |
| [004 — Exploitation et bascule](specs/004-exploitation-bascule/spec.md) | Exécution, audit, remplacement de `veille` |

Les choix techniques à reprendre dans les plans sont dans [docs/notes-plan.md](docs/notes-plan.md).
