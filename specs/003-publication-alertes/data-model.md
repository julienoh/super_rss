# Modèle de données : publication et alertes

`Collecte` est décrit dans la [spec 001](../001-collecte-sources/data-model.md), `Evaluation` et `Sujet` dans la
[spec 002](../002-evaluation-synthese/data-model.md).

## En mémoire, pendant un run

### Resultat

| Champ | Contenu |
|---|---|
| `valeur` | `échec`, `rien de nouveau`, `rien de pertinent`, `dégradé` ou `publié` |
| `cause` | Pour un échec, l'une des causes ci-dessous ; vide sinon |
| `detail` | Précision : message du service, nombre d'échecs et de reports ; peut être vide |

### Causes d'échec

Première ligne applicable. L'action attendue se déduit de la cause.

| Cause | Condition | Action attendue |
|---|---|---|
| Liste des technologies absente ou vide | `TechnologiesIllisibles` | Remplir le secret `TECHNOLOGIES_SUIVIES` |
| Fichier de sources illisible | `SourcesIllisibles` | Corriger `sources.opml` |
| Erreur interne | Toute autre exception | Ouvrir l'exécution et corriger l'erreur |
| Appels LLM arrêtés | `AppelsArretes`, ou `Evaluation.arret` non vide | Vérifier la clé, les crédits et les modèles réglés |
| Toutes les sources en erreur | Chaque source a une `erreur` | Attendre le prochain run ; si l'erreur persiste, vérifier les sources |
| Aucun article noté | Des articles à noter, aucun `noté` ni `exclu` | Attendre le prochain run ; si l'erreur persiste, vérifier le service LLM |
| Plus de la moitié des notations en échec | Échecs > (notés + exclus + échecs) / 2 | Comme ci-dessus |
| Toutes les synthèses en échec | Au moins un lot, tous en `échec du service` | Comme ci-dessus |
| Plus de la moitié des sources en erreur, sans article retenu | Selon FR-008 | Comme pour toutes les sources |

Les trois premières interrompent le run : elles ne se cumulent pas avec les suivantes.

### Autres résultats

Dans cet ordre, si aucune cause d'échec ne s'applique :

1. **Rien de nouveau** : `Collecte.articles` est vide.
2. **Rien de pertinent** : `Evaluation.sujets` est vide. `detail` donne les échecs de notation ou de regroupement et les
   reports faute de temps (FR-010).
3. **Dégradé** : au moins un échec de notation, un regroupement en échec, un lot autre que `complet`, un article `reporté`, ou plus
   de la moitié des sources en erreur. `detail` donne chaque cas et le nombre total d'articles reportés, plafonds compris.
4. **Publié**. Un report dû à un plafond ne suffit pas à dégrader un run.

## Conservé entre deux runs : `etat.json`

```json
{
  "bulletin": {
    "date": "2026-12-30T10:47:12+00:00",
    "html": "<details>…</details>"
  },
  "panne": {
    "debut": "2026-12-31T05:17:40+00:00",
    "cause": "appels LLM arrêtés",
    "derniere_cause": "appels LLM arrêtés",
    "detail": "402 Insufficient credits",
    "runs": 3,
    "lien": "https://…"
  },
  "runs": [{"date": "2026-12-30T10:47:12+00:00", "resultat": "publié"}]
}
```

- `bulletin` : absent tant qu'aucun n'a paru. Son titre et son identifiant se déduisent de sa date.
- `panne` : présente seulement pendant une panne. `lien` mène au journal du dernier run en échec ou, à défaut, à son exécution.
- `runs` : du plus ancien au plus récent ; ceux de plus de 30 jours sont retirés. La spec 004 y ajoutera ses champs.
- Dates en UTC, affichées à l'heure de Paris. Un run est daté de son début.

## Effet d'un run sur l'état

| | Échec | Rien de nouveau ou de pertinent | Dégradé ou publié |
|---|---|---|---|
| `bulletin` | Inchangé | Inchangé | Remplacé |
| `panne` | Créée, ou dernière cause, détail, lien et nombre mis à jour | Retirée, reprise journalisée | Retirée, reprise journalisée |
| `runs` | Ajout | Ajout | Ajout |

## Contenu d'une entrée

| Élément | Règle |
|---|---|
| Ordre | Élément stratégique d'abord, puis jour, note et nombre d'articles, décroissants (FR-022) |
| Jour | Celui, à l'heure de Paris, du nouvel article daté le plus récent ; sans date, celui du bulletin |
| Nombre | `nouveaux` + `anciens` ; affiché à partir de 2, avec une étoile s'il y a des `anciens` |
| Note devant chaque source | Seulement si l'entrée cite plusieurs articles, anciens compris |
| `anciens` | Du plus récent au plus ancien selon `paru`, puis par note décroissante |
