# Système de notation proposé

Proposition du 2026-12-29, pas encore appliquée aux specs. Les points sont des valeurs de départ : ils seront réglés sur
vos notes des fiches, puis validés par vous.

## Principe

1. L'IA lit l'article et répond à des questions précises, au lieu de choisir une note.
2. Le code additionne les points et en tire une note de 1 à 5.
3. Un sujet paraît à partir de 4, comme aujourd'hui.

Le détail des points sera lisible dans le journal : une note surprenante pourra être expliquée, puis corrigée. Aucun appel
n'est ajouté, car les réponses remplacent la note dans l'appel actuel.

## Critères

| Critère | Question posée | Qui répond | Points |
|---|---|---|---|
| Obligation | L'article annonce-t-il une règle ou une échéance à respecter ? | IA | +2 |
| Risque | Décrit-il un risque pour une entreprise type : produit courant, fournisseur partagé, France, leçon valable ailleurs ? | IA | +2 |
| Mouvement | Un acteur change-t-il un prix, une règle, une offre ou une dépendance ? | IA | +2 |
| Chiffre | Donne-t-il un chiffre ou un retour d'expérience réutilisable ? | IA | +1 |
| Action | Y a-t-il quelque chose à prévoir (+1) ou à faire tout de suite (+2) ? | IA | +1 ou +2 |
| Technologie suivie | Le titre ou l'essentiel cite-t-il une ligne de `technologies.txt` ? | Code | +1 |
| Couverture | Au moins deux sources distinctes en parlent-elles ? | Code | +1 |
| Effet limité | L'effet se limite-t-il à un autre pays ou à un secteur éloigné ? | IA | −1 |
| Opinion | Est-ce une opinion sans faits ? | IA | −1 |
| Promotion | Est-ce un contenu promotionnel ? | IA | −2 |

- **Risque et effet limité s'excluent** : un incident à l'étranger dont la leçon vaut ailleurs est un risque, sans malus.
- **Gravité technique ou exploitation active** : aucun point à elles seules.

| Points | 0 ou moins | 1 | 2 | 3 ou 4 | 5 et plus |
|---|---|---|---|---|---|
| Note | 1 | 2 | 3 | 4 | 5 |

## Exclusions, avant tout calcul

- **Hors périmètre** : ni IA, ni cybersécurité, ni informatique d'entreprise.
- **Payant illisible** : l'essentiel est réservé aux abonnés. Un article payant dont l'essentiel est lisible est gardé, avec
  la mention « payant ».
- **Récapitulatif** : pas exclu d'office, car vous avez donné 5 à R34.

Un article exclu est journalisé avec son motif.

## Couverture

Le bonus s'applique au sujet, après regroupement : points du meilleur article, plus 1. Les articles notés 3 doivent donc
aussi entrer dans le regroupement, sinon un événement très repris ne pourrait jamais passer de 3 à 4.

## Exemples

| Article | Calcul | Note calculée | Votre note sur l'article |
|---|---|---|---|
| R09 Ivanti ITSM piraté | risque 2 + tout de suite 2 + technologie 1 = 5 | 5 | 5 |
| R63 AWS vend SecNumCloud | mouvement 2 + à prévoir 1 + technologie 1 = 4 | 4 | 5 |
| R40 Panne d'Azure | risque 2 + technologie 1 = 3 | 4 | 4 |
| R25 Société Générale | chiffre 1 + technologie 1 = 2 | 3 | 4 |
| R52 ShinyHunters inculpés | effet limité −1 | 1 | 3 |

## Premier essai

Les critères de chaque fiche sont dans `fiches.csv`. Je les ai remplis moi-même, puis comparés à vos 98 notes **sur les
articles**. Les points n'ont pas été ajustés après ce calcul.

| Mesure | 98 articles notés | dont 24 tirés au hasard |
|---|---|---|
| Même décision « paraît ou non » | 71 | 19 |
| Paraît à tort | 17 | 3 |
| Écarté à tort | 10 | 2 |
| Même note | 26 | 8 |

Pour comparer : tout publier donnerait la bonne décision 55 fois sur 98. Le système fait mieux, mais il n'est pas prêt.

Ce que les écarts montrent, à confirmer avec vos notes des fiches :

- **Trop de 5** : 27 calculés, contre 17 donnés. Une faille avec action immédiate sur une technologie suivie atteint déjà 5.
- **Failles surnotées** : PaperCut (R56), la faille SMB de Windows (R71) et la porte dérobée d'anacron (R29) obtiennent 5 ;
  vous leur aviez donné 3.
- **Retours d'expérience sous-notés** : R25 obtient 3 et R126 obtient 2, alors que vous leur aviez donné 4 et 5. Un chiffre
  seul ne vaut sans doute pas assez.
- **Prises de position sous-notées** : R19, R65 et R107, sur la sécurité de l'IA, obtiennent 2 ; vous leur aviez donné 4.
- **Bonus de couverture trop facile** : le service de traduction de Proton passe de 3 à 4, ce que le jeu cherche à éviter.
- **Liste des technologies trop large** : 63 articles sur 132 en citent une, dont 23 seulement OpenAI, Anthropic ou
  Mistral AI. Y garder ce que vous utilisez vraiment rendra ce point utile.

## Suite

1. Vous notez les fiches et corrigez `technologies.txt`.
2. Les points sont réglés sur les cas difficiles (R01 à R92), en nombres entiers.
3. Le réglage est vérifié sur les 40 articles tirés au hasard (R93 à R132), qui n'y servent pas.
4. Après votre validation, les specs sont modifiées une seule fois.

## Limites

- Je connaissais vos 98 notes en écrivant les fiches et les critères, et vous verrez l'ancienne note en notant : l'accord
  mesuré sera un peu optimiste.
- Le futur modèle peut répondre autrement que moi aux critères. Seul un essai avec lui le dira.
- Avec 132 notes, un réglage plus fin que le point entier ne serait pas fiable.
