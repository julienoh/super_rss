# super_rss

Digest de veille IA et cybersécurité : un LLM trie des flux RSS et en extrait, en français, la seule partie utile à un
décideur. Le résultat est publié dans un flux RSS. Successeur simplifié de [veille](https://github.com/julienoh/veille).

**État** : les quatre specs sont codées. Le projet n'est pas encore en service : restent les réglages de GitHub, un essai de 7 jours à côté
de `veille`, puis la bascule.

- **Flux** : `https://julienoh.github.io/super_rss/feed.xml`
- **Journaux des runs** : `https://julienoh.github.io/super_rss/`

## Spécifications

La [constitution](.specify/memory/constitution.md) fixe les principes. Les specs se réalisent dans l'ordre :

| Spec | Contenu |
|---|---|
| [001 — Collecte](specs/001-collecte-sources/spec.md) | Fenêtre de 72 h, reprise, plafonds, santé des sources |
| [002 — Notation et synthèse](specs/002-evaluation-synthese/spec.md) | Notation, partie stratégique, regroupement, dépense, modèles |
| [003 — Publication et alertes](specs/003-publication-alertes/spec.md) | Bulletin, résultat du run, alerte de panne |
| [004 — Exploitation et bascule](specs/004-exploitation-bascule/spec.md) | Exécution, audit, remplacement de `veille` |

## Installation

1. **Clé** : créer sur [OpenRouter](https://openrouter.ai/) une clé propre au projet, avec une limite de dépense.
2. **Secrets** : dans le dépôt GitHub, « Settings », « Secrets and variables », « Actions », créer :
   - `OPENROUTER_API_KEY` : la clé ;
   - `TECHNOLOGIES_SUIVIES` : une technologie par ligne, avec ses autres noms. Une ligne qui commence par `#` est un commentaire ; seule,
     elle donne une liste vide valable.

     ```text
     Microsoft Exchange : Exchange Server, Exchange Online
     FortiGate : FortiOS
     ```

   Cette liste ne doit jamais entrer dans le dépôt, qui est public.
3. **Pages** : dans « Settings », « Pages », choisir la source « GitHub Actions ».
4. **Notifications** : dans les réglages du compte GitHub, « Notifications », « Actions », demander les runs en échec.
5. **Copie du projet** : si le dépôt n'est pas `julienoh/super_rss`, modifier `ADRESSE_SITE` dans [reglages.py](reglages.py) avant le premier run.
6. **Premier run** : dans l'onglet « Actions », choisir « Digest », puis « Run workflow ».
7. **Lecture** : s'abonner au flux dans son lecteur RSS.

## Fonctionnement

- **Un digest par jour**, entre 6 h et 12 h, heure de Paris, ou plus tard si GitHub prend du retard. Quatre créneaux sont prévus : le
  premier qui réussit produit le digest, les suivants s'arrêtent aussitôt.
- **À la demande** : même bouton que pour le premier run. Le nouveau bulletin remplace le précédent.
- **Coût** : 1 $ au plus par run, et le prix réel est dans chaque journal. Si les quatre créneaux échouent, la journée coûte 4 $ au plus.
- **Contrôle** : la fin du bulletin mène au journal du run, puis à la liste des runs des 30 derniers jours.

**Réglages** : modèles, points de notation, seuil, limites de dépense et de durée sont dans [reglages.py](reglages.py), chacun avec son
explication. Les consignes données aux modèles sont dans [prompts/](prompts/). Les horaires sont dans
[digest.yml](.github/workflows/digest.yml).

**Sources** : ajouter ou retirer une ligne `outline` dans [sources.opml](sources.opml) suffit. Le format est décrit dans
[son contrat](specs/001-collecte-sources/contracts/sources-opml.md).

## Dépannage

Un run en échec place une alerte dans le flux, avec sa cause. Elle disparaît au premier run réussi. Ne rien faire suffit souvent : le
créneau suivant réessaie.

| Cause affichée | Que faire |
|---|---|
| Liste des technologies absente ou vide | Remplir le secret `TECHNOLOGIES_SUIVIES` |
| Fichier de sources illisible | Corriger `sources.opml` ; le détail indique l'erreur |
| Appels LLM arrêtés | Vérifier la clé, les crédits et la limite de dépense sur OpenRouter, puis les modèles dans `reglages.py` |
| Toutes les sources, ou plus de la moitié, en erreur | Attendre un run ; si l'erreur persiste, vérifier les sources citées dans le journal |
| Aucun article noté, plus de la moitié des notations ou toutes les synthèses en échec | Attendre un run ; si l'erreur persiste, vérifier l'état d'OpenRouter et le modèle |
| Erreur interne | Chercher dans le journal du run le type de l'erreur et sa ligne dans le code, puis la corriger |

| Problème sans alerte dans le flux | Que faire |
|---|---|
| Étape « Tests » en échec | Corriger le code ; aucun appel payant n'a eu lieu |
| Étape « Digest » en échec | Le run a été interrompu ou n'a pas pu écrire ses fichiers. Rien n'est enregistré : relancer un digest |
| Étape « Enregistrer » en échec | Rien n'est en ligne : relancer un digest, qui sera payant |
| Tâche `mise_en_ligne` en échec | La relancer seule avec « Re-run failed jobs » ; vérifier que Pages est activé |
| Plus aucun run | GitHub a pu arrêter la planification : la réactiver dans l'onglet « Actions » |

## Développement

Prérequis : [uv](https://docs.astral.sh/uv/), qui fournit Python 3.12 et les dépendances.

```sh
# Tests, sans accès à internet ; ils sont aussi lancés à chaque push
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests

# Essai de la collecte sur les vrais flux ; rien n'est enregistré
uv run --python 3.12 --with-requirements requirements.txt python collecte.py
```

Les essais avec les vrais modèles sont **payants** : voir le
[quickstart de la spec 002](specs/002-evaluation-synthese/quickstart.md). Pour voir un flux d'exemple dans un lecteur RSS, suivre celui de
la [spec 003](specs/003-publication-alertes/quickstart.md).
