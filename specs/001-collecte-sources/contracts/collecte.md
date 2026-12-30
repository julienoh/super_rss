# Contrat : fonctions offertes aux autres specs

Les types sont décrits dans [data-model.md](../data-model.md). `maintenant` est toujours fourni par l'appelant, avec son fuseau
horaire : les tests fixent ainsi l'heure du run.

## `collecte.py`

| Fonction | Rôle |
|---|---|
| `lire_sources(chemin) -> list[Source]` | Lit le fichier de sources. Une source mal saisie est renvoyée avec son `defaut`. Lève `SourcesIllisibles`, avec la cause, si aucune source n'est utilisable |
| `collecter(sources, etat, maintenant, telecharger=…) -> Collecte` | Lit les flux et choisit les articles. Ne modifie pas `etat` et ne lève pas d'exception pour une source en erreur. Ne lit pas une source mal saisie. `telecharger` est remplacé dans les tests |
| `telecharger(adresse, delai) -> (contenu, erreur)` | Lit une adresse en 15 s au plus. L'un des deux résultats est vide |

`python collecte.py` lance une collecte et affiche les sources, les comptes et les articles choisis. Rien n'est enregistré.

## `etat.py`

| Fonction | Rôle |
|---|---|
| `charger(chemin) -> dict` | Lit l'état ; vide s'il est absent ou illisible |
| `cloturer(etat, collecte, traites, echecs, en_echec, maintenant) -> list[str]` | Applique au run les règles de clôture ; renvoie les identifiants des articles abandonnés pendant ce run |
| `enregistrer(etat, chemin)` | Remplace le fichier en une seule opération |

`cloturer` ne s'appelle qu'après une collecte. Si `lire_sources` lève `SourcesIllisibles`, l'état reste inchangé : une liste de
sources vide effacerait le suivi de toutes les sources.

Arguments de `cloturer` fournis par les specs 002 et 003 :

- `traites` : identifiants des articles archivés, publiés, exclus ou écartés par le plafond de synthèse (FR-007).
- `echecs` : identifiants des articles dont la notation a échoué, chacun avec `True` si l'échec lui est propre et `False`
  s'il vient du service (spec 002, FR-017).
- `en_echec` : résultat du run (spec 003, FR-008).

Un article transmis qui n'est ni dans `traites` ni dans `echecs` est reporté : l'appelant le journalise, et il revient au run
suivant.

## Journal

Les deux modules écrivent par `logging`, sous les noms `collecte` et `etat`. Sont journalisés un par un : source en erreur et
sa cause, article reporté et son motif, article écarté faute d'adresse et de titre, adresse ou date invalide d'un article,
article abandonné, état absent ou illisible. La spec 004 en fait le journal du run.
