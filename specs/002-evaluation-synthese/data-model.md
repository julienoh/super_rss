# Modèle de données : notation et synthèse par LLM

`Article` et `Collecte` sont décrits dans la [spec 001](../001-collecte-sources/data-model.md).

## En mémoire, pendant un run

### Lecture

| Champ | Contenu |
|---|---|
| `texte` | Texte transmis à la notation, nettoyé et coupé à 12 000 caractères ; jamais enregistré ni journalisé (FR-024) |
| `origine` | `page`, `flux` (résumé) ou `titre` (ni page, ni résumé) |
| `cause` | Raison du repli ; vide si `origine` vaut `page` |
| `longueur` | Longueur avant coupe |

### Notation

Une par article transmis.

| Champ | Contenu |
|---|---|
| `article`, `lecture` | L'article et son texte |
| `etat` | `noté`, `exclu`, `échec de contenu`, `échec du service` ou `reporté` |
| `cause` | Motif de l'exclusion, de l'échec ou du report ; vide si noté |
| `note` | 1 à 5 si `noté`, aucune sinon |
| `note_origine` | 5 si la note a été ramenée à 4 (FR-037), aucune sinon |
| `calcul` | Critères remplis et leurs points, ou « produit (nom) » |
| `payant` | Vrai si l'article est payant mais lisible |
| `essentiel`, `consequence`, `faits` | La fiche, sur une ligne par champ ; 300, 200 et 500 caractères au plus |
| `preuve` | Phrase de preuve trouvée ou non ; la phrase n'est pas gardée |

**Fiche absente** : `essentiel` manquant ou d'un autre type, ou trois champs vides. Le résumé du flux, coupé à 1 000
caractères, la remplace ou, à défaut, le titre. L'article compte comme sans élément stratégique et le cas est journalisé.

### Sujet

| Champ | Contenu |
|---|---|
| `nouveaux` | Notations de ses nouveaux articles, par note décroissante ; au moins une |
| `anciens` | Articles déjà parus, par identifiant, sans ceux qui figurent parmi les nouveaux ; mêmes champs que dans `etat.json` |
| `publie` | Le sujet publié auquel il se rattache, ou aucun |
| `note` | Note du sujet, voir plus bas |
| `sources` | Nombre de sources distinctes de ses nouveaux articles : nom de domaine ou, sans adresse, nom de la source |
| `titre`, `texte`, `explicite`, `deduite` | La synthèse. Si elle manque, `titre` est le titre d'origine du nouvel article le mieux noté, et les autres sont vides. `deduite` n'est jamais conservée (FR-039) |

`strategique` (un nouvel article a un `essentiel`) et le nombre d'articles se déduisent : ils ne sont pas stockés.

### Appel

Un par requête envoyée, nouvelles tentatives comprises : `role`, `objet` (articles concernés), `modele`, `fournisseur`, `duree`, `envoyes`,
`cache`, `recus`, `raisonnement`, `prix` (aucun si inconnu), `erreur`, `coupee` (réponse coupée par la limite de taille).

### Evaluation

Résultat transmis aux specs 003 et 004.

| Champ | Contenu |
|---|---|
| `notations` | Une par article transmis |
| `sujets` | Sujets retenus, dans l'ordre de FR-011 |
| `archives`, `ecartes` | Sujets sous le seuil ; sujets au-delà de 140 articles |
| `regroupement` | Cause de son échec ; vide s'il a réussi ou n'était pas nécessaire |
| `lots` | Pour chaque lot : ses sujets et son résultat, `complet`, `partiel`, `échec de contenu` ou `échec du service` |
| `arret` | Cause de l'arrêt des appels ; vide sinon. Non vide : run en échec (spec 003, FR-008) |
| `durees` | Secondes passées dans chaque étape : pages, notation, regroupement, synthèse (spec 004, FR-008, partie 7) |
| `traites`, `echecs` | Arguments de `etat.cloturer`, voir plus bas |

## Conservé entre deux runs : clé `sujets` d'`etat.json`

```json
"sujets": [
  {
    "titre": "MongoDB corrige une faille exploitée d'Ops Manager",
    "texte": "…",
    "explicite": "…",
    "articles": {
      "https://example.org/ops-manager": {
        "adresse": "http://example.org/ops-manager?utm_source=rss",
        "source": "Exemple", "note": 5, "payant": false, "paru": "2026-12-30"
      }
    }
  }
]
```

- Les articles sont rangés par `Article.identifiant`, qui sert à reconnaître un article mis à jour. `adresse` est celle du lien.
- La date d'un sujet est la date `paru` la plus récente de ses articles : elle n'est pas stockée.
- Un article paru il y a plus de 14 jours est ignoré à la lecture et retiré au bulletin suivant, comme un sujet sans article.
- Écrit seulement quand un bulletin paraît (FR-027). Taille estimée : moins de 1 Mo.
- Sujet publié de nouveau sans texte : son `titre` affiché est conservé, avec le dernier `texte` et la dernière `explicite`
  obtenus.

## De la réponse à la note

Première règle applicable :

1. `hors_perimetre` vrai, ou `payant` = `illisible` : **exclu**.
2. `produit` rempli et trouvé dans la liste des technologies : **5**.
3. `produit` rempli, absent de la liste, ni « Sujet IA » ni « Incident en France » : **2**.
4. Sinon, somme des points : 0 ou moins → **1**, 1 → **2**, 2 → **3**, 3 ou 4 → **4**, 5 et plus → **5**.

Puis une note de 5 sans élément stratégique devient 4.

## Des notations aux sujets

1. Articles notés 1 : archivés. Notés 2 ou plus : soumis au regroupement s'ils sont au moins deux, ou s'il existe des sujets
   publiés depuis 14 jours.
2. Groupes de la réponse, puis un sujet par article restant.
3. Sujet publié de chaque groupe : le plus récent parmi ceux qui contiennent l'un de ses articles ; à défaut, celui que donne le
   LLM. Deux groupes rattachés au même sujet publié n'en font qu'un.
4. Note : la plus élevée des nouveaux articles, +1 à partir de 2 sources, +2 à partir de 4, sans dépasser 5 ; 4 au plus sans
   élément stratégique.
5. Note de 4 ou plus : retenu. Sinon : archivé.
6. Tri : élément stratégique, note, nombre d'articles, date la plus récente. Jusqu'à 140 articles, un sujet comptant pour 10 au
   plus ; un sujet qui ne tient pas est écarté et les suivants sont essayés.
7. Lots de 10 articles au plus, dans cet ordre. Un sujet plus gros y envoie ses 10 articles les mieux notés.

## État final de chaque article

| Situation | Transmis à `etat.cloturer` |
|---|---|
| Archivé, publié, exclu ou écarté par le plafond | `traites` |
| Échec de contenu de sa notation | `echecs`, `True` |
| Échec du service pendant sa notation | `echecs`, `False` |
| Non noté faute de temps, ou après l'arrêt des appels | Aucun des deux : reporté et journalisé |
