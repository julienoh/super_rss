# super_rss

Digest de veille IA et cybersécurité : un LLM trie des flux RSS et en extrait, en français, la seule partie utile à un
décideur. Le résultat est publié dans un flux RSS. Successeur simplifié de [veille](https://github.com/julienoh/veille).

**État** : la collecte (spec 001), la notation et la synthèse (spec 002) sont codées et essayées sur de vrais
articles. La publication et les alertes (spec 003) sont codées et essayées sur un flux d'exemple. Reste l'exécution planifiée (spec 004). Aucun digest n'est encore produit.

## Spécifications

La [constitution](.specify/memory/constitution.md) fixe les principes. Les specs se réalisent dans l'ordre :

| Spec | Contenu |
|---|---|
| [001 — Collecte](specs/001-collecte-sources/spec.md) | Fenêtre de 72 h, reprise, plafonds, santé des sources |
| [002 — Notation et synthèse](specs/002-evaluation-synthese/spec.md) | Notation, partie stratégique, regroupement, dépense, modèles |
| [003 — Publication et alertes](specs/003-publication-alertes/spec.md) | Bulletin, résultat du run, alerte de panne |
| [004 — Exploitation et bascule](specs/004-exploitation-bascule/spec.md) | Exécution, audit, remplacement de `veille` |

## Utilisation

Prérequis : [uv](https://docs.astral.sh/uv/), qui fournit Python 3.12 et les dépendances.

```sh
# Tests, sans accès à internet
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests

# Essai de la collecte sur les vrais flux ; rien n'est enregistré
uv run --python 3.12 --with-requirements requirements.txt python collecte.py
```

**Sources** : ajouter ou retirer une ligne `outline` dans [sources.opml](sources.opml) suffit. Le format est décrit dans
[son contrat](specs/001-collecte-sources/contracts/sources-opml.md). Les valeurs réglables sont dans
[reglages.py](reglages.py) : modèles, points de notation, seuil, limites de dépense et de durée. Les consignes données aux modèles
sont dans [prompts/](prompts/).

**Notation et synthèse** : les essais avec les vrais modèles sont **payants** et demandent une clé OpenRouter et la liste des
technologies suivies, qui ne doit jamais entrer dans le dépôt. Les commandes sont dans
[quickstart.md](specs/002-evaluation-synthese/quickstart.md).

**Publication** : le flux sera à l'adresse `https://julienoh.github.io/super_rss/feed.xml` une fois le projet en service. Pour voir
un flux d'exemple dans un lecteur RSS, suivre [quickstart.md](specs/003-publication-alertes/quickstart.md).

## Notes techniques

Les choix techniques à reprendre dans les plans sont dans [docs/notes-plan.md](docs/notes-plan.md).
