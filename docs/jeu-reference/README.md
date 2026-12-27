# Jeu de référence de la notation

132 articles notés par le propriétaire, qui servent d'étalon pour régler et vérifier la notation : prompt, signaux,
poids, seuil et bonus de couverture. On les rejoue à chaque changement de prompt ou de modèle, et l'on compare les notes
obtenues aux vôtres.

## À remplir

**Ne pas ouvrir `notes-veille.csv` avant d'avoir fini** : voir les notes de `veille` influencerait les vôtres.

### `articles.csv` : une note par article

Notez chaque article seul, comme s'il était le seul à parler de son sujet. Ouvrez le lien si le titre et le résumé ne
suffisent pas.

| Colonne | À remplir |
|---|---|
| `note` | 5 : à lire aujourd'hui, une action peut être nécessaire. 4 : je veux le voir dans le digest. 3 : limite, je m'en passe. 2 : sans intérêt pour moi. 1 : bruit |
| `exclusion` | Vide, ou un code si l'article ne doit jamais compter, quel que soit son sujet : `recapitulatif`, `promotion`, `rumeur`, `hors_perimetre`, `opinion_sans_faits` |
| `commentaire` | Facultatif : ce qui a décidé la note |

Un article exclu reçoit quand même une note : elle sert à vérifier que l'exclusion est juste.

### `evenements.csv` : une note par événement

16 événements sont couverts par plusieurs articles du jeu. Ils servent à régler le bonus de couverture.

| Colonne | À remplir |
|---|---|
| `meme_evenement` | `oui` si tous les articles listés rapportent bien le même événement, sinon `non` et les numéros à retirer en commentaire |
| `note` | La note que mérite l'événement, compte tenu de sa couverture par plusieurs sources |

### `exemples-strategiques.md` : rien à remplir

Dix entrées de bulletin au format visé, tirées d'articles déjà notés. Elles montrent ce qu'on attend du modèle : la partie
stratégique de l'article, et non son résumé.

## Contenu

Le jeu a deux strates, indiquées dans `notes-veille.csv` :

- **Cas difficiles** (R01 à R92) : choisis pour leur intérêt de test. Ils servent à régler les poids et la frontière
  entre les notes 3 et 4. Ils ne représentent pas les flux réels : les articles bien notés y sont surreprésentés.
- **Échantillon aléatoire** (R93 à R132) : 40 articles tirés au hasard parmi les 380 autres articles de la période,
  sans choix humain. Il sert à mesurer la qualité réelle de la notation (taux d'accord, faux positifs, volume). Ses
  articles ne sont rattachés à aucun événement, même quand ils en partagent le sujet.

Cas difficiles :

| Origine | Articles | Choix |
|---|---|---|
| Notés 5 par `veille` | 17 | Failles exploitées, incidents en France, fuites de données hors d'Europe |
| Notés 4 | 24 | Analyses, réglementation, IA et cyber, retours d'expérience |
| Notés 3 | 18 | Annonces de modèles, tribunes, contenus d'éditeurs, récapitulatifs |
| Archivés (1 ou 2) | 33 | Avis du CERT-FR, newsletters, promotions, hors sujet, et doublons écartés par `veille` |

Les événements mêlent des articles bien et mal notés par `veille`, par exemple le discours de Satya Nadella (5 sources,
notes de 4 à « archivé ») ou le service de traduction de Proton (3 sources, tous archivés). Le bonus de couverture doit
faire monter le premier sans faire monter le second.

Les articles sont mélangés au hasard pour que leur ordre ne suggère pas de note.

## Origine et limites

- Articles parus du 21 au 25 décembre 2026, tirés des bulletins de `veille` et des flux de ses sources, hors arXiv :
  472 articles en tout. Cinq sources n'ont pas répondu à la lecture des flux (The Record, VentureBeat, AI News,
  Frenchweb, Maddyness) : leurs articles archivés manquent, et l'échantillon aléatoire les sous-représente.
- L'échantillon aléatoire compte 2 articles notés 5 par `veille`, 5 notés 4, 9 notés 3 et 24 archivés.
- `veille` notait sur le résumé du flux, avec `deepseek/deepseek-v4-flash` et la grille de `prompt.py`. super_rss
  notera sur le texte de la page.
- `veille` ne publiait que les notes 3 à 5. Un article paru pendant la période, absent des bulletins, a été archivé :
  sa note `≤2` est déduite. Certains sont des doublons écartés par sa déduplication, et non des articles mal notés.
- Le résumé est celui du flux, coupé à 300 caractères ; 18 articles n'en ont pas, leur flux ne le donnant plus.
- Les pages peuvent changer ou disparaître : le jeu garde l'adresse, pas le texte (spec 002, FR-024).
