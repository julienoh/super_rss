# Contrat : consignes et réponses du LLM

## Fichiers

`prompts/notation.txt`, `prompts/regroupement.txt` et `prompts/synthese.txt`. Jusqu'à leur création, le texte des trois
consignes est dans [docs/notes-plan.md](../../../docs/notes-plan.md). Il est ensuite retiré de ce fichier, et `mesure.py` lit
celui de la notation dans `prompts/`.

- Une ligne `---` sépare la partie fixe, envoyée en message `system`, de la partie propre à l'appel, envoyée en message `user`.
- Seuls les noms entre accolades prévus ci-dessous sont remplacés, en un seul passage. Les autres accolades restent telles
  quelles.
- La partie fixe ne contient aucune valeur variable (FR-034).

| Fichier | Valeurs remplacées |
|---|---|
| `notation.txt` | `{titre}`, `{source}`, `{contenu}` |
| `regroupement.txt` | `{articles}`, `{sujets_publies}` |
| `synthese.txt` | `{period}`, `{sujets}` |

## Notation

Un objet JSON, éventuellement entouré d'une balise de code.

| Champ | Valeur acceptée | Sinon |
|---|---|---|
| `hors_perimetre`, `sujet_ia`, `incident_france`, `obligation`, `mouvement`, `risque`, `chiffre`, `effet_limite`, `promotion` | booléen | Échec de contenu |
| `action` | `aucune`, `a_prevoir`, `immediate` | Échec de contenu |
| `payant` | `non`, `lisible`, `illisible` | Échec de contenu |
| `produit` | texte, vide si sans objet | Échec de contenu |
| `essentiel`, `consequence`, `faits`, `passage` | texte | Champ vide, journalisé |

- Une réponse coupée est un échec de contenu.
- `passage` est cherché dans le titre et le texte transmis, après avoir unifié espaces, casse, apostrophes et guillemets et
  retiré le Markdown. Moins de 5 mots : introuvable. Il est ensuite jeté.

## Regroupement

Articles numérotés à partir de 1, avec titre, source et fiche. Sujets publiés numérotés `P1`, `P2`…, du plus récent au plus
ancien, avec date et titre.

- Ligne valide : numéros séparés par des virgules, dont au moins un article, et deux éléments au moins.
- `AUCUN` : aucun groupe. Une réponse sans ligne valide ni `AUCUN`, ou coupée, est un échec.
- Numéro inconnu : ignoré. Numéro répété : il reste dans son premier groupe. Les deux sont journalisés.
- Plusieurs sujets publiés sur une ligne : le plus récent, donc le plus petit numéro.

## Synthèse

`{sujets}` est une suite de blocs :

```text
<sujet id="1">
<deja_publie date="20/12">Titre, texte et conséquence explicite de la dernière synthèse</deja_publie>
<article>
Titre : …
Source : ZDNet France
Essentiel : …
Conséquence : …
Faits : …
</article>
</sujet>
```

- `<deja_publie>` n'est présent que pour un sujet qui revient. Seuls ses nouveaux articles sont fournis.
- Une ligne vide de la fiche n'est pas envoyée. Fiche absente : une seule ligne `Résumé du flux : …`, ou aucune.

Réponse : un bloc par sujet, avec les lignes `SUJET`, `TITRE`, `RESUME`, `EXPLICITE` et `DEDUITE`.

| Cas | Traitement |
|---|---|
| `SUJET`, `TITRE` ou `RESUME` absent, numéro inconnu ou répété | Bloc écarté, journalisé ; un sujet sans aucun bloc valide reste sans texte et le lot est `partiel` |
| Réponse coupée | Dernier bloc écarté, car sans doute incomplet ; lot `partiel` |
| Aucun bloc valide | Lot en échec de contenu |
| `EXPLICITE` ou `DEDUITE` absente | Sujet publié sans elle, journalisé ; `AUCUNE` est une réponse normale |
| Sujet sans élément stratégique | `EXPLICITE` et `DEDUITE` retirées |
| Aucune fiche du sujet n'a de conséquence | `EXPLICITE` retirée : rien ne la justifie |
| `DEDUITE` identique à `EXPLICITE`, espaces et casse unifiés | `DEDUITE` retirée |
| Adresse web dans un champ | Retirée ; d'un lien Markdown, le texte est gardé (FR-007) |
| Titre de plus de 90 caractères | Publié tel quel |
