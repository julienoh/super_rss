# Contrat : fonctions offertes à la spec 004

Les types sont décrits dans [data-model.md](../data-model.md). `maintenant` est le début du run, avec son fuseau horaire.

## Enchaînement attendu (spec 004)

1. Contrôles, collecte et évaluation ([spec 002](../../002-evaluation-synthese/contracts/evaluation.md)). Si `Appels.verifier` remplit
   `arret`, l'appelant lève `AppelsArretes(arret)`.
2. `resultat.determiner` ou, si une exception a interrompu le run, `resultat.interrompu`.
3. Si le résultat est « publié » ou « dégradé » : `publication.composer_bulletin`, puis `sujets.memoriser`.
4. `publication.suivre`, puis `etat.cloturer` si la collecte a eu lieu.
5. `publication.ecrire_flux` et `etat.enregistrer`.

Si l'étape 3, 4 ou 5 échoue, le run est en échec dans l'outil d'exécution et rien n'est mis en ligne : le flux précédent reste.

## Fonctions

| Fonction | Rôle |
|---|---|
| `resultat.determiner(collecte, evaluation) -> Resultat` | Résultat d'un run allé à son terme. Fonction pure |
| `resultat.interrompu(erreur) -> Resultat` | Échec correspondant à une exception. Pour une erreur imprévue, `detail` est vide ; l'appelant la journalise |
| `publication.composer_bulletin(sujets, resultat, collecte, maintenant, journal=None) -> str` | HTML du bulletin. `journal` : `(adresse, prix)`, `prix` étant le texte à afficher, par exemple « 0,031 $ » |
| `publication.suivre(etat, resultat, maintenant, bulletin="", lien="")` | Met à jour `bulletin`, `panne` et `runs`. `lien` : journal du run ou, à défaut, son exécution |
| `publication.ecrire_flux(etat, chemin, maintenant)` | Écrit le flux en entier, d'abord dans un fichier temporaire. Lève l'erreur si l'écriture échoue |

## Lien du journal

Le prix figure dans le bulletin : l'appelant fixe le nom et le prix du journal après le dernier appel LLM et avant l'étape 3
(spec 004, FR-021). Sans journal, seul « Tous les journaux » figure (FR-024).

## Journal

Le module `publication` journalise le début et la fin d'une panne, avec sa durée, et une adresse d'article rendue inactive.
