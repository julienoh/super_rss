# Contrat : fonctions offertes aux autres specs

Les types sont décrits dans [data-model.md](../data-model.md). `depart` et `maintenant` sont fournis par l'appelant, avec leur
fuseau horaire : les tests simulent ainsi un run commencé depuis 20 minutes.

## Enchaînement attendu (spec 004)

1. `notation.lire_technologies` : une erreur met le run en échec avant tout appel.
2. `Appels(…).verifier()` : même effet si `arret` est rempli.
3. `collecte.collecter`, puis `sujets.evaluer`.
4. Résultat du run, puis la suite décrite dans la [spec 004](../../004-exploitation-bascule/contracts/execution.md).
   `sujets.memoriser` n'est appelé que si un bulletin paraît.

## Fonctions

| Fonction | Rôle |
|---|---|
| `notation.lire_technologies(liste) -> list[str]` | Lit la valeur du secret : une technologie par ligne, `Nom : autre nom, autre nom`, `#` pour un commentaire. Lève `TechnologiesIllisibles` si elle est absente ou vide ; un simple commentaire donne une liste vide valide |
| `llm.Appels(cle, depart, roles=reglages.ROLES)` | Appels d'un run et leurs plafonds. Attributs : `depart`, `arret` (cause ou vide), `detail` (liste d'`Appel`), `depense` |
| `Appels.verifier()` | Contrôle sans frais la clé, les trois modèles et leur raisonnement |
| `Appels.demander(role, consigne, contenu, objet) -> (texte, coupee)` | Envoie un appel et ses nouvelles tentatives. Lève `EchecContenu`, `EchecService`, `HorsDelai` ou `AppelsArretes` |
| `pages.lire_pages(articles, depart) -> dict[str, Lecture]` | Lit les pages, par identifiant d'article. Ne lève pas d'exception pour une page |
| `sujets.evaluer(articles, etat, technologies, appels, maintenant, lire=pages.lire_pages) -> Evaluation` | Enchaîne lecture, notation, regroupement, sélection et synthèse. Ne modifie pas `etat` |
| `sujets.memoriser(etat, sujets, maintenant)` | Ajoute les sujets publiés à la mémoire et la purge |

Un rôle de `reglages.ROLES` contient `modele`, `raisonnement`, `reponse`, `budget_raisonnement` et, facultatif, `fournisseur`, que
`mesure.py --fournisseur` utilise.

La clé est lue dans `OPENROUTER_API_KEY` et la liste dans `TECHNOLOGIES_SUIVIES`, par l'appelant.

## Lancement direct

- `python sujets.py [N]` : collecte réelle, puis évaluation des N premiers articles, sans état. Affiche notes, groupes,
  synthèses, durées et prix. **Appels payants.** N'enregistre rien.
- `python sujets.py --pieges` : même chose sur `docs/jeu-reference/pieges.json`, sans collecte ni lecture de page (FR-032).

## Journal

Les modules écrivent par `logging`, sous les noms `pages`, `llm`, `notation` et `sujets`. Sont journalisés un par un : repli et
sa cause, article exclu, en échec ou reporté, fiche absente, phrase de preuve introuvable, nouvelle tentative, arrêt des appels,
numéro de groupe inconnu ou répété, sujet écarté par le plafond, lot en échec ou coupé, sujet sans texte, conséquence manquante,
adresse retirée. Jamais : la clé, la liste des technologies, le texte des pages, la phrase de preuve ni la demande envoyée.
