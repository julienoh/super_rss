# Modèle de données : collecte des sources et reprise

## En mémoire, pendant un run

### Source

| Champ | Contenu |
|---|---|
| `nom` | Nom affiché ; unique parmi les sources valides. À défaut de nom, l'adresse |
| `adresse` | Adresse du flux ; identifie la source dans l'état. Une adresse modifiée est une source nouvelle |
| `defaut` | Cause si la source est mal saisie (FR-001) ; vide sinon |

### Article

| Champ | Contenu |
|---|---|
| `identifiant` | Adresse normalisée ou, à défaut, `titre:` suivi du titre ([research.md](./research.md), R4) |
| `titre` | Sans balises HTML, espaces réduits ; peut être vide |
| `adresse` | Adresse d'origine, celle qui sera publiée ; vide si ce n'est pas une adresse web valide |
| `resume` | Résumé du flux, sans balises HTML, espaces réduits ; peut être vide |
| `date` | Date en UTC, ou aucune (absente, invalide, postérieure au run, ou article mis à jour) |
| `source` | Nom de la source |

Un article sans adresse ni titre est écarté et journalisé.

### Collecte

Résultat d'une collecte, transmis aux specs 002 à 004.

| Champ | Contenu |
|---|---|
| `articles` | Articles à noter, dans l'ordre de FR-010 ; 400 au plus |
| `reportes` | Articles au-delà d'un plafond, avec leur motif : « plafond par source » ou « plafond du run » |
| `vus` | Identifiants de toutes les entrées des flux lus, dans la fenêtre ou non |
| `sources` | Pour chaque source du fichier : la source (nom et adresse), état, erreur éventuelle, nombre d'articles récupérés, date du dernier article |
| `comptes` | Articles récupérés dans la fenêtre, déjà traités, mis à jour, doublons et abandonnés |

## Conservé entre deux runs : `etat.json`

```json
{
  "sources": {
    "https://next.ink/feed/": {
      "dernier_article": "2026-12-30T14:05:00+00:00",
      "derniere_lecture": "2026-12-30T05:17:42+00:00"
    }
  },
  "traites": {"https://next.ink/215000/exemple": {"vu": "2026-12-30", "empreinte": "9f2c4e1b7a05"}},
  "echecs": {"https://example.org/refuse": {"nombre": 2, "vu": "2026-12-30"}}
}
```

- `derniere_lecture` : dernière lecture réussie par un run non en échec ; absente si la source n'a jamais été lue.
- `traites[].empreinte` : 12 premiers caractères du SHA-256 du titre et du résumé de la version traitée (`Article.titre`,
  `Article.resume`), sans aucun espace : une balise retirée peut en laisser un.
- `traites[].vu` et `echecs[].vu` : jour, à l'heure de Paris, de la dernière apparition de l'article dans un flux.
- Un article abandonné est un article dont `nombre` atteint 3. Il n'a pas d'autre marque.
- Les specs suivantes ajoutent leurs propres clés ; ce module conserve celles qu'il ne connaît pas.
- Fichier absent : état vide, simple mention dans le journal. Fichier illisible : état vide, journalisé comme erreur.

## Sélection des articles

Dans cet ordre, pour chaque run :

1. **Fenêtre** : garder les articles sans date, et ceux datés de 72 heures avant la `derniere_lecture` de leur source, ou plus
   récents ; si elle n'a jamais été lue, 72 heures avant le run. Garder aussi les articles mis à jour, et ceux qui ont un compteur
   d'échecs inférieur à 3.
2. **Doublons** : de chaque identifiant, garder la première entrée, dans l'ordre du fichier de sources puis du flux.
3. **Mémoire** : écarter les articles traités et inchangés, et les abandonnés.
4. **Tri** : du plus récent au plus ancien, sans date en dernier ; à égalité, ordre du fichier de sources, puis du flux.
5. **Plafonds** : 50 par source, puis 400 au total. Le reste est reporté.

**Article mis à jour** (FR-017) : article traité dont aucune entrée, dans les flux lus, n'a plus l'empreinte conservée. Il
devient un article sans date. Comparer toutes ses entrées évite de faire revenir un article inchangé quand deux entrées ont la
même adresse et des titres différents (cas vu chez OpenAI).

## État d'une source

La première règle applicable l'emporte. Les jours sont ceux du calendrier, à l'heure de Paris.

| État | Condition |
|---|---|
| Défaillante | Mal saisie ; ou en erreur, et jamais lue ou dernière lecture réussie il y a 3 jours ou plus |
| En erreur | En erreur pendant ce run |
| Muette | Sans erreur, et dernier article vieux de plus de 30 jours |
| Correcte | Tous les autres cas |

**Date du dernier article** : la plus récente parmi la date déjà conservée et les dates du flux. Si le flux n'a aucun
article daté, un article nouveau, c'est-à-dire ni traité ni compté en échec, compte à la date du run (FR-013). Si une source
lue sans erreur n'a encore aucune date, celle du run sert de départ.

## Clôture du run

| | Run non en échec | Run en échec |
|---|---|---|
| Articles traités | Ajoutés, avec l'empreinte de la version transmise ; leur compteur d'échecs est supprimé | Inchangés |
| Compteur d'échecs | +1 pour chaque notation en échec | +1 seulement pour les échecs propres à un article, et si le run en compte 5 au plus, hors échecs du service |
| `derniere_lecture` | Date du run, pour les sources lues sans erreur | Inchangée |
| `dernier_article` | Mis à jour | Mis à jour |
| Dates d'apparition | Rafraîchies pour les articles vus, **puis** purge de ceux non vus depuis plus de 14 jours | Inchangées, sans purge ; un compteur créé ou augmenté prend la date du run |
| Source retirée du fichier | Suivi supprimé | Suivi supprimé |
| Source mal saisie | Suivi inchangé | Suivi inchangé |

Un article dont le compteur atteint 3 est journalisé comme abandonné, une seule fois. Il n'est plus transmis tant que son
compteur est conservé, comme un article traité.
