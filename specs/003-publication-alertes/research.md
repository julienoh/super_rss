# Recherche : publication et alertes

Choix techniques. Le comportement attendu est dans [spec.md](./spec.md).

## R1. Écriture du flux

- **Décision** : `xml.etree.ElementTree`, de la bibliothèque standard. Le HTML du bulletin va dans `description`, échappé par la
  bibliothèque.
- **Raison** : le flux a deux éléments au plus et une dizaine de balises. `feedgen`, utilisé par `veille`, ajouterait une dépendance.
- **Essai du 2026-12-30** : un flux écrit ainsi est relu sans erreur par `feedparser`, et le HTML revient identique.
- **Caractères interdits** : `xml.etree` écrit sans erreur des caractères que XML interdit (contrôles, U+FFFE, U+FFFF), et le flux entier
  devient illisible. `llm.ligne` retire les contrôles, mais **pas U+FFFE ni U+FFFF** (même essai). L'écriture du flux retire donc
  elle-même tout caractère interdit, à un seul endroit.
- **Validateur du W3C** (SC-005), le 2026-12-31 : aucune erreur sur cinq flux (vide, bulletin seul, panne seule, panne ou silence avec
  bulletin). Seul avertissement, une date peu plausible, car les flux d'exemple sont datés dans le futur. Le site étant en panne, son
  [code](https://github.com/w3c/feedvalidator) (`e270098`) a été lancé en local ; il signale bien les fautes d'un flux témoin.
- **Écartés** : `feedgen` ; `content:encoded` en plus de `description`, qui répéterait le même contenu.

## R2. HTML d'une entrée

- **Décision** : `<details><summary><strong>titre</strong></summary>`, puis un `<p>` par partie. Ni liste, ni style, ni script. Le
  format exact est dans [contracts/flux.md](./contracts/flux.md).
- **Raison** : ce sont les balises que NetNewsWire replie (vérifié le 2026-12-21, avec un seul `<p>`). Les `<p>` gardent les parties
  séparées si le lecteur retire les balises de dépliage.
- **Essai dans NetNewsWire**, par le propriétaire, le 2026-12-31, avec plusieurs `<p>` par entrée : **réussi**. Titres seuls visibles et
  sans retrait, dépliage au clic, alerte avant le bulletin, balises d'un titre piégé affichées comme du texte.
- **Limite** : un lecteur qui filtre comme `feedparser` retire `<summary>` et garde `<details>` ; le titre pourrait y être masqué.
- **Neutralisation** : chaque texte passe par `llm.ligne`, puis `html.escape`. Une adresse n'est active que si elle commence par
  `http://` ou `https://` ; sinon, le nom de la source s'affiche sans lien.

## R3. Flux reconstruit à chaque run

- **Décision** : `etat.json` garde le HTML du dernier bulletin ; le flux est réécrit en entier à partir de l'état.
- **Raison** : ajouter ou retirer une alerte ne touche pas au bulletin (FR-003), et il n'y a jamais à relire le flux publié.
- **Écarté** : relire `feed.xml` pour en extraire le bulletin, comme le faisait la migration de `veille`.

## R4. Résultat d'un run

- **Décision** : une fonction pure pour un run allé à son terme, une autre pour un run interrompu par une exception.
- **Moitié des notations** : échecs divisés par les notations faites, c'est-à-dire notés, exclus et en échec. Un exclu est une
  notation réussie. Un article reporté n'a pas été noté : il ne compte pas.
- **Aucun article noté** : si tous sont en échec ou reportés, le run est en échec.
- **Sources en erreur** : toute source qui a une erreur pendant ce run, mal saisie comprise.
- **Cause et détail séparés** : la cause est un texte fixe du code, seul repris dans le titre de l'alerte. Le détail, qui peut venir
  du service LLM, est échappé et n'apparaît que dans le corps.
- **Erreur imprévue** : cause « erreur interne », sans détail dans le flux, qui est public. La pile est dans le journal du run.

## R5. Panne

- **Décision** : l'identifiant et la date de l'alerte viennent du début de la panne ; ils ne changent pas tant qu'elle dure. Le lecteur
  RSS ne présente donc qu'une alerte (SC-002).
- L'action attendue est celle de la dernière cause : c'est elle qui bloque aujourd'hui.

## R6. Silence

- **Décision** : N = nombre de journées entre la journée du run et la plus récente de ces trois : dernier bulletin, dernier run en
  échec, veille du premier run. Alerte à partir de 2. La journée va de 6 h à 6 h (spec 004, FR-016).
- **Une journée sans aucun run compte** : le lecteur n'a rien reçu, et c'est le calcul le plus simple. Validé par le propriétaire le
  2026-12-30.
- **Nombre affiché** : les journées depuis le dernier bulletin ou la veille du premier run, sans tenir compte des échecs. N ne sert
  qu'au déclenchement et à l'identifiant.
- **Conséquence** : panne et silence s'excluent d'eux-mêmes, car un échec du jour ramène N à 0.
- **Limite acceptée** : les runs ne sont gardés que 30 jours. Après 30 jours de silence sans aucun bulletin connu, ou après un échec
  plus ancien, N est approximatif et l'alerte peut changer d'identifiant,
  donc réapparaître comme nouvelle.
- **Écarté** : un compteur conservé dans l'état, alors qu'il se déduit.

## R7. Adresse

- **Décision** : `https://julienoh.github.io/super_rss/feed.xml`, sur le modèle de `veille`. La liste des runs est la page d'accueil du
  même site. Validé par le propriétaire le 2026-12-30.
- **À vérifier avant l'essai** (spec 004) : Pages est à activer sur le dépôt ; l'adresse ne répondra qu'ensuite.
- Changer cette adresse plus tard oblige à se réabonner, et change l'identifiant des bulletins.
