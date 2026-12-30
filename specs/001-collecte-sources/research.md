# Recherche : collecte des sources et reprise

Mesures faites le 2026-12-30 depuis un poste personnel, sur les flux réels. Celles depuis GitHub restent à faire pendant
l'essai.

## R1 — Télécharger les flux

- **Décision** : `urllib`, avec les en-têtes `User-Agent` et `Accept` de `feedparser` ; réponses gzip décompressées.
- **Raison** : aucune dépendance de plus. 40 des 41 sources répondent, en 5,4 s au total.
- **À savoir** : deepmind.google envoie du gzip sans qu'on le demande ; non décompressé, son flux donne zéro article.
- **Écartés** : `httpx`, refusé par schneier.com (403) ; le téléchargement de `feedparser`, sans limite de temps ;
  `trafilatura`, fait pour les pages HTML (spec 002) et non pour les dates et résumés d'un flux.

## R2 — Limiter l'attente à 15 secondes

- **Décision** : chaque téléchargement se fait dans un fil d'exécution « daemon », attendu 15 s au plus ; au-delà, la source
  est en erreur, « délai dépassé (15 s) ». Un `ThreadPoolExecutor` de 10 places lance ces lectures.
- **Raison** : le délai de `urllib` vaut par opération réseau, et non pour tout le téléchargement. Vérifié avec un serveur
  muet, un serveur qui envoie un octet toutes les 0,2 s et une adresse qui ne répond pas : 15,0 s chaque fois. 41 sources
  muettes : 75,0 s, pour 90 autorisées (SC-006).
- **Limite acceptée** : une lecture abandonnée peut continuer en arrière-plan. Elle ne retarde ni la suite ni la fin du run.
- **Écarté** : lire par blocs en surveillant l'heure. La connexion, la négociation TLS et les redirections y échappent.

## R3 — Reconnaître un flux illisible

- **Décision** : une source est en erreur si la réponse HTTP est une erreur, ou si `feedparser` ne trouve aucune entrée et
  signale un défaut (`bozo`) ou ne reconnaît aucun format de flux (`version` vide). Un flux imparfait qui a des entrées est
  utilisé. Un flux valide mais vide n'est pas en erreur.
- **Raison** : `feedparser` ne lève pas d'exception. Sans le contrôle de `version`, une page HTML bien formée renvoyée à la
  place du flux passerait pour un flux vide (vérifié).
- **À savoir** : pour une réponse vide, `version` n'existe pas du tout. Le lire avec `.get("version")`, sinon une exception
  interrompt la collecte.
- **Entrée mal formée** : `urlsplit("http://[invalide/x")` et la conversion de `9999-12-31T23:59:59-10:00`, soit l'an 10000 en
  UTC, lèvent `ValueError` (vérifié). Sans garde, une seule entrée arrêterait la collecte à chaque run. L'adresse devient vide,
  la date absente ; toute autre exception d'analyse ne met en erreur que sa source.
- **Date illisible** : `feedparser` ignore sans erreur une date comme `Mon, 31 Feb 2026 10:00:00 GMT` (vérifié). Elle se
  reconnaît à un champ `published` ou `updated` rempli, sans date analysée. Elle est journalisée comme une date invalide,
  même si la date de mise à jour, lisible, remplace celle de publication (R5).
- **Constat** : The Record et Maddyness sont signalés `bozo` mais donnent bien leurs articles.
- Le contenu suffit à l'analyse, sans les en-têtes de la réponse : sur 40 flux, seuls des liens internes aux résumés
  changent, et leurs balises sont retirées.
- L'analyse a lieu après les téléchargements, dans l'ordre du fichier : 1,2 s pour 2 681 entrées.

## R4 — Identifier un article

- **Décision** : l'adresse normalisée, en clair : `https`, hôte en minuscules, sans fragment ni paramètre `utm_*`, `fbclid`,
  `gclid`, `mc_cid`, `mc_eid` ou `xtor`. Les autres paramètres gardent leur ordre et leur écriture. Sans adresse web :
  `titre:` suivi du titre.
- **Raison** : lisible dans `etat.json`, donc vérifiable à la main, sans empreinte à calculer.
- **Vérifié** sur 2 681 entrées : deux adresses en double, chacune sur deux entrées du flux d'OpenAI, dont une avec deux titres
  différents. ZDNet France ajoute `#xtor=RSS-1` et Frenchweb quatre paramètres `utm_*`.

## R5 — Dater un article

- **Décision** : date de publication, sinon de mise à jour, en UTC. Une date postérieure au run est ignorée : l'article est
  traité comme non daté (décision du propriétaire, 2026-12-30).
- **Raison** : Dark Reading publie un événement daté du 9 février 2027. Il passerait en tête du tri et masquerait pendant des
  semaines une source devenue muette.
- **Conséquence** : un léger décalage d'horloge d'une source classe ses derniers articles après les autres. Sans effet tant
  que le plafond de 400 n'est pas atteint.

## R6 — Reprendre sans file d'attente

- **Décision** : aucun fichier d'articles en attente. Un article reporté ou en échec n'est pas marqué comme traité ; il
  revient tant qu'il est dans son flux et dans la fenêtre. La fenêtre n'écarte pas un article en échec : son compteur suffit à
  le reconnaître, et il garde ainsi ses trois essais après une longue panne.
- **Début de la fenêtre** : 72 h avant la dernière lecture réussie, et non à cette lecture. CERT-FR date ses 40 entrées à
  minuit : un avis paru après le run de 6 h serait daté d'avant, donc perdu après une panne de plus de 3 jours. `veille`, qui
  repart de son dernier run réussi, n'a pas vu 39 des 358 articles parus du 21 au 28 décembre, dont 12 de CERT-FR.
- **Raison** : `pending.json` pèse 2,2 Mo dans `veille`. La fenêtre de 72 h et la mémoire des articles traités suffisent.
- **Limite acceptée** par la constitution (principe V) : un article qui sort du flux ou de la fenêtre avant d'être repris est
  perdu ; son dernier report journalisé en est la trace.

## R7 — Clôturer un run

- **Décision** : une seule fonction, `cloturer`, modifie l'état, d'après trois informations : articles traités, notations en
  échec et run en échec ou non. Les règles sont dans [data-model.md](./data-model.md).
- **Point sensible** : après une panne de plus de 14 jours, le premier run réussi rafraîchit les dates d'apparition **avant**
  de purger. Dans l'ordre inverse, des articles déjà lus et encore dans leur flux reviendraient comme nouveaux. `veille` a
  connu une panne de 44 jours.
- **Limite acceptée** : si une seule source est en erreur plus de 14 jours, ses articles déjà traités, sans date ou
  des 72 heures qui précèdent la panne, peuvent revenir une fois.

## R8 — Enregistrer l'état

- **Décision** : un seul fichier JSON, `etat.json`, écrit dans un fichier temporaire puis renommé.
- **Raison** : le renommage est atomique ; un run interrompu laisse l'ancien fichier intact (spec 004, FR-006).
- **Écarté** : quatre fichiers, comme dans `veille`, qui peuvent se contredire.

## R9 — Liste de départ

- **Décision** : les 44 sources de `veille`, sans les deux flux arXiv ni AI News, soit 41 ; sans catégories.
- **VentureBeat** : gardé par le propriétaire. Son hébergeur renvoie une épreuve anti-robots (429, `x-vercel-mitigated:
  challenge`), sur ce flux comme sur le flux général. Il sera signalé comme défaillant tant qu'elle dure ; elle n'est pas
  contournée.
- **Microsoft AI et The DFIR Report**, qui étaient à vérifier, répondent ; leurs derniers articles ont 26 et 16 jours.

## R10 — Reconnaître un article mis à jour

- **Décision** : garder avec chaque article traité une empreinte de son titre et de son résumé ; s'il change, l'article revient
  comme un article sans date (choix du propriétaire, 2026-12-30).
- **Raison** : CERT-FR met à jour ses alertes à la même adresse, avec leur date d'origine. CERTFR-2026-ALE-020, du 9 décembre,
  signale une exploitation active le 10 et un ver le 17 ; le résumé du flux reprend chaque fois la dernière mise à jour.
- **Vérifié** : aucune différence sur 2 679 entrées lues deux fois à 35 secondes d'écart.
- **À mesurer pendant l'essai** : le nombre d'articles « mis à jour » par run, affiché dans le journal. Une source qui réécrit
  tous ses résumés en ferait revenir 50 au plus par run (FR-010).
- **Plusieurs entrées de même adresse** : l'article n'est mis à jour que si aucune n'a plus la version traitée. Ne comparer
  que la première le faisait revenir une fois sans changement, quand elle était hors de la fenêtre (vérifié).
- **Limites acceptées**, si leurs textes diffèrent : l'article revient une fois quand le flux de la version traitée est en
  erreur ; un changement dans l'autre flux seul n'est pas vu. Aucun article n'était dans deux flux le 2026-12-30.
- **Écarté** : se fier à la mention « [Màj] » du titre, qui ne signale que la première mise à jour.
