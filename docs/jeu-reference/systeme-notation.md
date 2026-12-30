# Réglage de la notation

Comment les points ont été réglés sur les notes du propriétaire, et ce qu'on peut en attendre. **La règle en vigueur est
dans la spec 002** (FR-001, FR-040 à FR-042) ; ce document en garde les preuves.

## Points de départ et points retenus

| Critère | Départ | Retenu | Raison du changement |
|---|---|---|---|
| Sujet IA | — | +2 | 39 articles sur 54 ont 4 ou 5 |
| Incident en France | — | +2 | Les 8 articles ont 4 ou 5 |
| Obligation | +2 | +2 | |
| Mouvement d'acteur | +2 | +2 | |
| Risque | +2 | +1 | Seul, il faisait paraître trop d'articles |
| Action à prévoir / immédiate | +1 / +2 | +1 / +2 | |
| Chiffre ou retour d'expérience | +1 | +1 | |
| Effet limité | −1 | −1 | |
| Promotion | −2 | −3 | |
| Opinion sans faits | −1 | retiré | Des prises de position sur l'IA ont 4 |
| Technologie citée | +1 | remplacé | Le produit attaqué donne 5 s'il est suivi, 2 sinon |
| Plusieurs sources | +1 point | +1 ou +2 sur la note | Décision du propriétaire, voir plus bas |

## Résultat

Nombre de fois où la décision « paraît ou non » est celle du propriétaire :

| | 92 cas difficiles (réglage) | 40 au hasard (vérification) | Total |
|---|---|---|---|
| Points de départ | 62 | 27 | 89 (67 %) |
| **Règle retenue** | **79** | **30** | **109 (83 %)** |
| `veille`, au même seuil de 4 | 53 | 24 | 77 (58 %) |
| Ne rien publier | 34 | 25 | 59 (45 %) |

- **Erreurs** : 11 articles paraissent à tort et 12 sont écartés à tort. Trois de ces 12 portent sur Ivanti : le
  propriétaire leur avait donné 4 ou 5, puis a choisi la règle des produits non suivis.
- **Par sujet**, comme dans le bulletin, avec le relèvement : 87 décisions justes sur 106 (82 %).
- **À attendre en réel : 75 à 80 %.** L'échantillon au hasard donne 75 %, et un réglage refait en cachant une partie des cas
  difficiles donnait 81 %.
- **Maximum réaliste : environ 90 %.** Entre un article et sa fiche, le propriétaire prend lui-même la même décision 89 fois
  sur 98.

## Ce que disent les notes

- **Fiche ou article** : 70 notes sur 98 sont identiques, 94 à un point près. La fiche suffit donc à décider.
- **Failles** : la gravité ne compte pas, le produit compte. Les 9 articles sur Apple, Windows, le noyau Linux, Trellix et
  Keycloak ont 4 ou 5. Les 11 sur MongoDB, PaperCut, PingAM, LastPass, anacron, PyMilvus et Govee ont tous 3.
- **Incidents** : les 8 articles sur une organisation française ont 4 ou 5. KFC Japon, Sompo et Guitar Center ont 2, mais
  deux services publics étrangers ont 4 : le portail japonais (R58) et le fisc britannique (R117).
- **Volume** : sur la période, le propriétaire garderait environ 40 articles par jour, la règle 47 et `veille` 21.
- **Regroupement** : E07 et E13 ne sont pas un même événement ; R18 et R81 sont à sortir de E09 et E11. Ces réponses
  serviront à tester le regroupement.

## Relèvement selon le nombre de sources

Le propriétaire a choisi de relever la note quand plusieurs sources reprennent un événement. L'ampleur a été réglée sur les
14 événements confirmés : +1 à partir de 2 sources, +2 à partir de 4.

- **Produits non suivis** : MongoDB, Ivanti et PaperCut passent de 2 à 3, soit exactement la note donnée à leur événement.
- **+1 par source supplémentaire** est écarté : MongoDB et PaperCut paraîtraient, alors que leur événement a 3.
- **+2 à partir de 4 sources** n'est pas vérifié : aucun événement du jeu sur un produit non suivi n'atteint 4 sources. Ce
  palier laisse paraître une faille majeure d'un produit oublié dans la liste.
- **Effet limité ailleurs** : 13 décisions justes sur 14, avec ou sans relèvement. Il fait surtout passer des 4 à 5.

## Limites

- **Le 5 n'est pas fiable** : sur 32 articles calculés à 5, 9 ont 5 chez le propriétaire. La règle sait dire ce qui paraît,
  pas ce qui est le plus important.
- **Critères ajoutés après coup** : « Sujet IA », « Incident en France » et la règle des produits viennent de la lecture des
  notes. L'échantillon au hasard ne contient aucun incident français et presque aucune faille de produit : il ne vérifie
  pas ces deux points.
- **Technologies suivies déduites des notes** : le propriétaire doit compléter la liste secrète. Une technologie oubliée
  donne 2 à ses failles.
- **Critères remplis par Claude**, en connaissant les 98 premières notes : le futur modèle peut répondre autrement. Il
  devra atteindre 75 % sur les articles de ce jeu sans produit attaqué avant la bascule (spec 002, SC-008).
