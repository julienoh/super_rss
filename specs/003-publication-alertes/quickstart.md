# Vérifier la publication et les alertes

À suivre une fois le code écrit. Prérequis : [uv](https://docs.astral.sh/uv/), qui fournit Python 3.12.

## Tests automatisés

```sh
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests
```

Attendu : tout réussit, sans accès à internet, sans clé et sans dépense.

| À prouver | Spec | Principe |
|---|---|---|
| Chacun des cinq résultats, et chaque cause d'échec du [modèle de données](./data-model.md) | US3, FR-007, FR-008 | IV |
| 2 échecs sur 50 : dégradé ; 30 sur 50 : échec ; exactement la moitié : pas d'échec ; exclus comptés, reportés ignorés | US3 | IV |
| 30 sources en erreur sur 42 : dégradé avec un bulletin, échec sans article retenu ; toutes : échec | US3 | IV |
| Un seul lot refusé pour son contenu : dégradé ; service en panne : échec | FR-008 | IV |
| Rien de pertinent : échecs de notation ou de regroupement et reports faute de temps mentionnés | FR-010 | IV |
| Erreur imprévue : « erreur interne », sans détail dans le flux | FR-008 | IV |
| Trois échecs puis une reprise : une alerte, même identifiant, bulletin conservé à l'identique, reprise journalisée | US2, FR-003, FR-012, FR-014 | IV |
| Cause qui change : la première en titre, la dernière dans le corps, avec son action | FR-013 | IV |
| Silence : rien après 1 journée, alerte après 2, mise à jour ensuite, retirée au bulletin | US2, FR-025 | IV |
| Silence : journée comptée de 6 h à 6 h, journée sans run comptée, échec qui interrompt, décompte depuis le premier run | FR-025 | IV |
| Ordre : élément stratégique, jour, note, nombre ; article sans date | US4, FR-022 | |
| « (3) », « (3*) », aucun nombre pour un seul article ; notes des liens ; « Déjà paru » ; « (payant) » | US4, FR-019 à FR-023, FR-027 | |
| Tous les sujets et tous leurs articles présents, même sans texte de synthèse | US4, FR-017, SC-004 | V |
| Balises échappées ; lien non web inactif ; caractères interdits en XML retirés | US1, FR-004 | |
| Pied : sources défaillantes, muettes, mal saisies ; toutes celles en erreur au-delà de la moitié ; absent sans anomalie | US5, FR-006 | IV |
| Liens des journaux, avec et sans journal du run | FR-024 | |
| Flux relu sans erreur par `feedparser` : vide, avec alerte, avec bulletin, avec les deux | FR-002, SC-005 | |

## Essai dans NetNewsWire

```sh
uv run --python 3.12 --with-requirements requirements.txt python tests/exemple_flux.py DOSSIER
python3 -m http.server --directory DOSSIER --bind 127.0.0.1 8000
```

La première commande écrit `DOSSIER/feed.xml`, avec des sujets fictifs et une alerte. S'abonner à
`http://127.0.0.1:8000/feed.xml`, puis vérifier :

- les titres seuls sont visibles, un par ligne, sans retrait ;
- un clic affiche le résumé, chaque conséquence sur sa ligne, puis les liens ; un second clic les masque ;
- le lien ouvre l'article, et l'alerte précède le bulletin.

## Validateur RSS (SC-005)

Coller le contenu du fichier d'exemple dans le [validateur du W3C](https://validator.w3.org/feed/), en saisie directe. Attendu :
aucune erreur. Un avertissement sur `<details>` ou sur l'adresse `self` est sans effet.
