# Contrat : le flux RSS

RSS 2.0, à `https://julienoh.github.io/super_rss/feed.xml`. Éléments, dans l'ordre : l'alerte en cours s'il y en a une, puis le dernier
bulletin s'il y en a un. Sans l'un ni l'autre, le flux est vide mais valide.

## Canal

`title`, `link` (accueil du site), `description`, `language` (`fr`), `lastBuildDate` et `atom:link` `rel="self"`.

## Éléments

| | Bulletin | Panne | Silence |
|---|---|---|---|
| `title` | Digest du 30/12/2026 à 11h47 | ⚠ Veille en panne depuis le 31/12 : *cause initiale* | ⚠ Aucun bulletin depuis N jours |
| `guid` | adresse du flux, puis `#bulletin-` et la date du run | `#panne-` et la date de début | `#silence-` et la journée de départ du décompte |
| `pubDate` | Date du run | Début de la panne | 6 h, au deuxième jour du décompte |

`guid` porte `isPermaLink="false"`. Les titres ne contiennent aucun texte externe.

## Bulletin

Une entrée, présentée ici sur plusieurs lignes mais écrite sans retour à la ligne ni retrait :

```html
<details><summary><strong>5/5 - Titre (3*)</strong></summary>
<p>Résumé stratégique.</p>
<p>Conséquence explicite : …</p>
<p>Conséquence déduite IA : …</p>
<p>5/5 <a href="…">Next.ink</a> · 4/5 <a href="…">ZDNet France</a> (payant)<br>Déjà paru : 4/5 <a href="…">Le Monde Informatique</a> (19/12)</p></details>
```

- Une partie vide n'a pas de `<p>`. Un sujet sans texte n'a que son titre et ses liens.
- Une entrée d'un seul article : `<p><a href="…">Next.ink</a></p>`.
- Article sans adresse web : le nom de la source, sans lien.

Puis, seulement s'il y a lieu (FR-006) :

```html
<p>Run dégradé : 2 notations en échec, 5 articles reportés</p>
<p>Sources à vérifier :<br>The Record : défaillante, délai dépassé (15 s)<br>BAIR Blog : muette</p>
```

Enfin, toujours :

```html
<p><a href="…">Journal du 30/12/2026 (0,031 $)</a> · <a href="…">Tous les journaux</a></p>
```

## Alertes

Un `<p>` par ligne.

- **Panne** : date de début, cause initiale, dernière cause si elle a changé, détail, nombre de runs en échec, action attendue, lien
  vers le dernier run en échec, lien vers tous les journaux.
- **Silence** : nombre de jours depuis le dernier bulletin, même si un échec a interrompu le décompte, date du dernier bulletin ou « aucun bulletin encore publié », date et résultat des 5 derniers runs au
  plus, lien vers tous les journaux.
