# Vérifier la collecte

À suivre une fois le code écrit. Prérequis : [uv](https://docs.astral.sh/uv/), qui fournit Python 3.12.

## Tests automatisés

```sh
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests
```

Attendu : tout réussit, sans accès à internet. Les tests de délai utilisent un serveur local et une limite réduite, pour que
la suite reste rapide.

| À prouver | Spec | Principe |
|---|---|---|
| Une seconde collecte ne renvoie que les ajouts ; même adresse avec `utm_source` ou en `http` reconnue | US1 | V |
| Article traité dont le titre ou le résumé change : transmis une fois par changement, même après 72 h ; balises et espaces ignorés ; deux entrées de même adresse ne le font pas revenir | US1, FR-017 | |
| Même résultat quel que soit l'ordre des réponses | US1, FR-015 | |
| Dix notations en échec, puis dix articles de nouveau transmis, même sortis de la fenêtre | US2 | V |
| Run en échec : articles traités et dernières lectures inchangés | US2, FR-009 | V |
| Abandon au troisième échec, y compris quand l'article met seul le run en échec ; aucun compteur au-delà de 5 articles ou pour une panne du service | US2, FR-008 | V |
| Source en erreur 5 jours : articles de ces 5 jours transmis à son retour, même datés d'avant la dernière lecture réussie | US2, FR-004 | V |
| Panne de 20 jours : aucun article déjà traité et encore dans son flux ne revient | FR-006 | V |
| 800 articles, dont 300 d'une source : 50 et 400 au plus, bon ordre, chaque report journalisé | US3 | III |
| Article daté après le run : transmis, classé en dernier, sans effet sur la source muette | FR-010, FR-013 | |
| Source inaccessible, trop lente, vide, illisible ou remplacée par une page HTML : erreur journalisée, autres sources lues | US4, FR-002 | IV |
| Adresse ou date invalide dans une entrée : article gardé, erreur journalisée ; analyse d'un flux qui échoue : seule sa source est en erreur | FR-002 | IV |
| Défaillante après 3 jours ou si jamais lue ; muette après 30 jours ; retour à la normale | US4 | IV |
| Source ajoutée puis retirée ; son suivi disparaît ; adresse modifiée : source nouvelle, lue sur 72 heures | US5 | |
| Source mal saisie : signalée, autres sources lues ; fichier absent, invalide ou sans source valide : `SourcesIllisibles` | US5, FR-001 | IV |
| État absent, illisible, ou écriture interrompue | Cas limites ; spec 004, FR-006 | IV |

## Essai sur les flux réels

```sh
uv run --python 3.12 --with-requirements requirements.txt python collecte.py
```

Attendu, d'après la mesure du 2026-12-30 : moins de 15 secondes, 41 sources dont VentureBeat défaillante, environ 250 articles
choisis, 50 au plus par source. Rien n'est enregistré : `git status` ne montre aucun changement.

## Vérification manuelle

Importer `sources.opml` dans NetNewsWire : les 41 sources apparaissent (US5, scénario 3).
