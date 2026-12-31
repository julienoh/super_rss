# Comparaison des modèles de notation

Accord de chaque modèle avec les notes du propriétaire, sur les 132 articles du jeu de référence (spec 002, SC-008) : même
décision « paraît ou non », c'est-à-dire note de 4 ou plus. **Seuil : 99 articles sur 132 (75 %).** Mesures faites avec
`mesure.py` ; les réponses sont dans `mesures/`.

**Depuis**, SC-008 ne porte que sur les 105 articles sans produit attaqué, avec un seuil de 79. Les tableaux ci-dessous gardent les
132 articles. Sur ces 105, les réponses de `mesures/` donnent 73 à 78, et la mesure suivante de Mistral 5 Nano (`low`, consigne 2) 83.

## Consigne 1 (commit 0623d3c, empreinte `ce1a7812`), le 2026-12-30

| Modèle | Raisonnement | Accord | Cas difficiles | Au hasard | Paraissent / écartés à tort | Coût du test | Notation par mois | Total par mois | Durée médiane |
|---|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash 1214 | aucun | 95 (72 %) | 72/92 | 23/40 | 23 / 14 | 0,036 $ | 1,22 $ | 2,72 $ | 2,4 s |
| Mistral 5 Nano | low | 96 (73 %) | 71/92 | 25/40 | 22 / 14 | 0,051 $ | 1,74 $ | 3,24 $ | 6,8 s |
| Mistral 5 Flash | low | **99 (75 %)** | 73/92 | 26/40 | 23 / 10 | 0,089 $ | 3,05 $ | 4,55 $ | 9,8 s |
| Mistral 5 Nano | high | 98 (74 %) | 72/92 | 26/40 | 23 / 11 | 0,098 $ | 3,33 $ | 4,83 $ | 15,6 s |
| DeepSeek V4.1 Flash 1214 | high | **99 (75 %)** | 72/92 | 27/40 | 19 / 14 | 0,117 $ | 3,98 $ | 5,48 $ | 11,6 s |
| Mistral 5 Flash | high | **99 (75 %)** | 73/92 | 26/40 | 24 / 9 | 0,176 $ | 6,00 $ | 7,50 $ | 23,0 s |
| DeepSeek V4 Pro 0813 | aucun | 97 (73 %) | 72/92 | 25/40 | 23 / 12 | 0,390 $ | 13,28 $ | 14,78 $ | 2,7 s |

Pour comparaison : règle avec les critères de Claude, 109 (83 %) ; `veille`, 77 (58 %) ; ne rien publier, 59 (45 %).

## Consigne 2 (empreinte `32c510b6`), le 2026-12-30

« Chiffre », « Action », « Risque » et « Produit » sont resserrés (`prompts/notation.txt`).

| Modèle | Raisonnement | Accord | Cas difficiles | Au hasard | Paraissent / écartés à tort | Coût du test | Notation par mois | Total par mois | Durée médiane |
|---|---|---|---|---|---|---|---|---|---|
| Mistral 5 Nano | low | **101 (77 %)** | 74/92 | 27/40 | 19 / 12 | 0,057 $ | 1,93 $ | 3,43 $ | 7,8 s |
| DeepSeek V4.1 Flash 1214 | aucun | 97 (73 %) | 74/92 | 23/40 | 13 / 22 | 0,035 $ | 1,20 $ | 2,70 $ | 2,2 s |

Nombre de oui par critère, sur 132 articles :

| Critère | Claude | Nano, consigne 1 puis 2 | DeepSeek Flash, consigne 1 puis 2 |
|---|---|---|---|
| Chiffre | 30 | 95 → 41 | 94 → 14 |
| Action | 51 | 65 → 52 | 92 → 59 |
| Risque | 59 | 89 → 85 | 82 → 73 |

- **Nano** se rapproche des réponses de Claude : 11 articles gagnés, 6 perdus.
- **DeepSeek Flash** applique « Chiffre » trop strictement et écarte trop d'articles : 14 gagnés, 12 perdus.
- **Limites** : la consigne 2 a été écrite en regardant les erreurs sur ces mêmes articles, donc ces scores sont un peu
  optimistes. Les gains ne sont pas significatifs, et chaque modèle n'a été mesuré qu'une fois.

## Lire les prix

- **Notation par mois** : prix facturé pendant le test, ramené à 150 articles par jour. **Total** : avec environ 1,50 $ de
  regroupement et de synthèse (estimation de la spec 002, `research.md`, R13).
- **DeepSeek** a été facturé moins cher que le tarif affiché, grâce aux fournisseurs choisis par OpenRouter.
- **Mistral** : OpenRouter affiche une remise de 50 %, sans date de fin. L'accès sans rétention de données, utilisé ici, coûte
  25 % de plus que le tarif affiché. Un seul fournisseur.

## Lire les scores

- **Aucun écart entre les sept tests de la consigne 1 n'est significatif** : de 95 à 99, le hasard peut suffire.
- **Mistral 5** raisonne toujours : `low` est son niveau le plus bas. Il n'accepte pas la température 0.
- **Erreurs communes** : 20 articles sont mal classés dans ces sept tests, dont 15 que la règle de points classe mal aussi
  avec les critères de Claude.
- **Consigne 1 trop large** : « Chiffre » recevait 80 à 100 oui, contre 30 pour Claude. D'où la consigne 2.
