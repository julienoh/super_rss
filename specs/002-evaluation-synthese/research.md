# Recherche : notation et synthèse par LLM

Choix techniques, avec leurs mesures. Le comportement attendu est dans [spec.md](./spec.md).

## R1. Réutiliser le code de `mesure.py`

- **Décision** : le calcul de la note, la lecture de la liste des technologies, l'extraction du texte, le contrôle des réponses
  et celui de la phrase de preuve passent de `docs/jeu-reference/mesure.py` aux modules du pipeline. `mesure.py` les importe.
- **Raison** : SC-008 doit mesurer le code réellement utilisé, pas une copie qui peut s'en écarter.
- **À corriger au passage** : `mesure.py` accepte 10 Mo par page, n'écarte pas un texte plus court que le résumé (FR-021) et
  ne ramène pas à 4 une note de 5 sans élément stratégique (FR-037, sans effet sur la décision mesurée).
- **Écarté** : deux versions indépendantes, plus simples à livrer mais jamais sûres d'être identiques.

## R2. Lecture des pages

- **Outil** : trafilatura, choix du propriétaire du 2026-12-21.
- **Décision** : 10 threads. Dans chacun, téléchargement par `urllib` puis
  `trafilatura.extract(page, output_format="markdown", include_comments=False, include_tables=True)`, le tout en 15 s au plus.
  Au-delà de 3 Mo, avant ou après décompression, la page est abandonnée. Texte coupé à 12 000 caractères, sur une fin de
  phrase si possible.
- **Mesure du 2026-12-30**, depuis un poste personnel, sur les 257 articles du jour : 257 textes exploitables, en 43 s ; page
  la plus lente 9,4 s ; plus grosse page 1,62 Mo ; extraction 0,11 s au plus ; 4 539 caractères en médiane, 30 textes au-delà
  de 12 000. Avec le code final, le même jour : 257 pages sur 258 en 24 s, une erreur 429. Non mesuré depuis GitHub.
- **Options de trafilatura** (9 réglages comparés sur 80 pages le 2026-12-22) : sans les tableaux, un avis du CERT-FR perd sa
  ligne « Exploitation, CISA KEV » ; `favor_precision` perd du contenu ; `include_links` allonge le texte ; `favor_recall`,
  `deduplicate` et `fast` ne changent presque rien.
- **Écartés** : le téléchargement de trafilatura (délai, taille et redirections hors de notre contrôle), Wallabag (serveur et
  base de données), l'outil `web_fetch` d'OpenRouter (en bêta, et le modèle choisit lui-même d'ouvrir la page).

## R3. Contrôle du texte extrait

- **Décision** : utiliser le résumé du flux si le texte est vide, plus court que ce résumé, ou s'il partage moins de 10 % de
  ses suites de 4 mots avec `trafilatura.baseline(page)` alors que ce dernier est plus long.
- **Mesure du 2026-12-22**, sur 80 pages : les 3 mauvais textes sont repérés (deux de The Register, un de LessWrong), avec une
  fausse alerte (schneier.com). Le 2026-12-30, aucune alerte sur 257 pages. Seuil à revoir pendant l'essai.

## R4. Adresses publiques seulement

- **Décision** : vérifier l'adresse IP **une fois la connexion ouverte et avant l'envoi de la requête**, par une sous-classe de
  `http.client.HTTPConnection` et de sa version HTTPS. L'adresse est refusée si `ipaddress` ne la dit pas publique, si elle
  est multidiffusée, ou si c'est `168.63.129.16`, l'adresse interne d'Azure, qui héberge les machines de GitHub. Une IPv4 écrite en
  IPv6 (`::ffff:168.63.129.16`) est contrôlée comme l'IPv4. Schémas
  `http` et `https` seulement. L'ouvreur n'utilise aucun proxy.
- **Raison** : le contrôle s'applique ainsi à chaque redirection. Vérifier le nom avant d'ouvrir laisserait un serveur DNS
  piégé donner une adresse publique au contrôle, puis une adresse privée à la connexion.
- **Essai du 2026-12-30** : `127.0.0.1`, `localhost` et `2130706433` (la même adresse écrite en un seul nombre) refusés,
  aucune requête reçue par le serveur local ; 257 pages réelles sur 257 acceptées. Redirection vers une adresse
  locale refusée elle aussi (`tests/test_pages.py`).
- **À refuser aussi** : les adresses IPv6 `64:ff9b::/96`, que `ipaddress` dit publiques mais qui peuvent désigner une adresse
  IPv4 privée sur un réseau qui les traduit.

- **Tests** : le contrôle est une fonction à part, `pages.adresse_publique(ip)`, que les tests de lecture remplacent pour utiliser
  un serveur local.

## R5. Limite de temps réelle

- **Décision** : la limite de `collecte.telecharger` (un thread abandonné au bout du délai) devient une fonction partagée,
  `collecte.limiter`, utilisée aussi pour les pages et pour les appels LLM.
- **Raison** : le délai d'`urllib` vaut par opération réseau. Une réponse envoyée goutte à goutte le dépasserait sans fin.
- **Conséquence** : un appel LLM abandonné à 60 s peut être facturé sans que son prix soit connu. Il compte dans le nombre
  d'appels et son prix est « inconnu » (FR-043).

## R6. Appels à OpenRouter

- **Décision** : un `POST /chat/completions` par `urllib`, dans `llm.py`. Champs envoyés : `model`, `messages`, `max_tokens`,
  `reasoning` si un niveau est réglé, `provider.require_parameters` et, si le rôle en impose un, le fournisseur. Jamais `tools`, `plugins`, ni variante avec accès au web
  (FR-030) : un test contrôle la demande envoyée.
- **Paramètres optionnels** : température 0 et `response_format: json_object` (notation) ne sont envoyés que si le modèle les
  accepte, d'après `supported_parameters`. Mistral 5 refuse la température.
- **Vérification préalable** (FR-035), gratuite : `GET /key` puis `GET /models` avec la clé. Clé refusée, modèle absent ou
  niveau de raisonnement non accepté : arrêt. Service injoignable : le run continue, sans paramètre optionnel.
- **Prix** : `usage.cost`, avec `prompt_tokens`, `prompt_tokens_details.cached_tokens`, `completion_tokens` et
  `completion_tokens_details.reasoning_tokens`.

## R7. Classement des erreurs

Code HTTP ou, si la réponse 200 contient une erreur, son `error.code`. Documentation d'OpenRouter lue le 2026-12-30.
Première ligne applicable :

| Cas | Traitement |
|---|---|
| 402 avec `metadata.limit_source` = `openrouter_in_flight_budget` | Passager : trop d'appels en cours, pas des crédits épuisés |
| 403 avec `metadata.error_type` = `content_policy_violation` ou `refusal`, ou avec `metadata.patterns` | Contenu : modération, refus, ou filtre d'injection |
| 401, 402, 403, 404 | Fatal : arrêt des appels |
| 400, 413, 422 ; `finish_reason` = `content_filter` ; réponse vide ou invalide | Contenu, sans nouvelle tentative |
| 408, 409, 429, 5xx, délai, réseau, réponse HTTP illisible | Passager, puis échec du service |

- **Nouvelles tentatives** : 2 par appel, 20 par run. Attente de 2 s puis 8 s, ou celle de `Retry-After` si elle est plus
  longue. Au-delà de 60 s demandées, l'appel est abandonné. L'attente s'interrompt dès l'arrêt des appels.
- La limite de dépense de la clé arrive en 403, avec `limit_source` : elle est donc fatale, comme voulu.

## R8. Plafonds partagés

- **Décision** : un objet `Appels` par run porte la dépense, les tentatives restantes et la cause d'arrêt, protégées par un
  verrou. Chaque appel les contrôle, avec l'heure, juste avant de partir.
- Un plafond de dépense atteint ne met le run en échec que si un appel est alors refusé (FR-043).
- L'heure de départ est fournie par l'appelant : les 20 et 25 minutes courent depuis le début du run, tests compris (spec 004).
- Le nombre d'appels est borné par construction : 400 notations, 1 regroupement, 25 lots, 20 nouvelles tentatives.

## R9. Taille des réponses et raisonnement

- **Décision** : `max_tokens` = taille de la réponse + budget de raisonnement, réglés par rôle, en tokens.

| Rôle | Modèle | Raisonnement | Réponse | Budget de raisonnement |
|---|---|---|---|---|
| Notation | `mistralai/mistral-5-nano` | `low` | 1 500 | 8 000 |
| Regroupement | `mistralai/mistral-5-nano` | `low` | 2 000 | 14 000 |
| Synthèse | `deepseek/deepseek-v4-pro` | `none` (désactivé) | 6 000 | 0 |

- **Mesure** (132 articles, Nano `low`) : raisonnement 1 547 tokens en médiane et 6 112 au plus ; réponse 405 au plus ; durée
  7,8 s en médiane et 24,1 s au plus. Les valeurs des deux autres rôles sont des estimations.
- **Synthèse sans raisonnement** : 6 000 tokens demandent environ 53 s à 114 tokens par seconde, sous les 60 s de FR-012. Avec un
  budget de 4 000 de plus, 88 s. Effet sur la qualité des textes non mesuré.
- **Limite** : ces deux modèles règlent le raisonnement par niveau, sans budget propre en tokens. Le total est borné, mais un
  raisonnement plus long que son budget prendrait sur la réponse. Une notation coupée compte alors comme un échec, une synthèse
  coupée comme un échec partiel (FR-036). Seul un modèle qui accepte `reasoning.max_tokens` l'évite à coup sûr.

## R10. Contenus piégés

- **Décision** : une seule fonction nettoie tout contenu transmis. Elle unifie les sauts de ligne, retire les caractères
  Unicode `Cc`, `Cf` et `Cs`, les sélecteurs de variante et les autres caractères sans dessin (U+034F, U+3164…), sauf
  saut de ligne et tabulation, puis neutralise les balises de nos consignes. Les fiches et synthèses passent par elle dès leur réception, sur une seule ligne par champ.
- **Raison** : une fiche écrite d'après un article piégé reste une donnée non fiable ; un saut de ligne pourrait imiter un
  champ. `Cs` désigne des caractères incomplets, qu'un JSON peut contenir et qui empêcheraient d'écrire l'état.
- Les textes sont insérés dans la consigne en un seul passage : un article qui contient `{sujets_publies}` n'est pas remplacé.
- **Risque accepté** : un article piégé peut altérer les autres sujets de son appel. Un appel par sujet le réduirait, mais
  porterait le plafond de 25 à 140 synthèses.

## R11. Notation

- Points, seuils et relèvements dans `reglages.py` ; calcul dans une fonction pure, testée sans LLM.
- Le modèle ne connaît ni les points, ni le seuil, ni la liste des technologies : il ne peut pas viser une note.
- `essentiel` vient en premier dans le JSON : le modèle écrit dans l'ordre, et les critères s'appuient sur ce qu'il a trouvé.
- Technologies cherchées comme mots entiers, sans tenir compte de la casse, dans le seul champ `produit`. « Windows » apparaît
  souvent dans un titre sans être le produit attaqué.
- Le détail du calcul écrit « produit (nom) » que le produit soit suivi ou non. Aucun message d'erreur ne cite la liste.
- Consignes identiques d'un article à l'autre, placées avant lui (FR-034). **Effet nul mesuré avec Nano** : aucun token
  facturé au tarif du cache sur 132 appels. Le coût estimé n'en tient pas compte.

## R12. Sujets

- **Regroupement** : la réponse ne liste que les groupes ; tout autre article est un sujet à lui seul. Une réponse coupée est un
  échec : son dernier numéro peut être tronqué et réunir deux articles sans rapport.
- **Rattachement** : un article dont l'identifiant figure dans un sujet publié est un article mis à jour, sans marque à ajouter.
- **Sources distinctes** : comparer le nom de domaine sans `www.`, pas le nom du flux ; Le Monde Informatique a deux flux. Sans
  adresse, le nom de la source.
- **Plafond de 140** : un sujet y compte pour 10 articles au plus, soit ce que la synthèse en reçoit. Sinon, un événement
  repris par plus de 140 articles serait écarté alors qu'il est le plus important.
- **Lots** : remplis dans l'ordre de sélection. Deux lots voisins dépassent ensemble 10 articles : 140 articles tiennent donc
  en 25 lots.
- **Écarté** : former les lots au hasard ou par thème, ce qui séparerait un événement ou ajouterait une classification.

## R13. Coût estimé

Par mois, pour 150 articles notés et 75 retenus par jour : **3,43 $**, dont 1,93 $ de notation (mesuré le 2026-12-30, ramené à
ce volume) et 1,50 $ de regroupement et de synthèse (estimés).

| Étape | Tokens envoyés par jour | Tokens reçus par jour |
|---|---|---|
| Regroupement | 31 000 | moins de 1 000 |
| Synthèse avec conséquences | 26 000 | 16 000 |

Le raisonnement du regroupement n'est pas compris ; la synthèse ne raisonne pas. Un run de 400 articles coûterait environ 0,17 $ de notation, loin du
plafond de 1 $.

## R14. À mesurer avant la mise en service

Essais payants, lancés par le propriétaire avec sa clé ([quickstart.md](./quickstart.md)).

- **Durée d'un lot de synthèse** : principal risque. DeepSeek V4 Pro a écrit 114 tokens par seconde en médiane lors des mesures,
  et 27 au plus dans les 5 % d'appels les plus lents. Un lot de 20 sujets en demande environ 5 000 (estimation), soit 44 s sans
  raisonnement, pour 60 s autorisées (FR-012). Recours, dans l'ordre : changer de modèle (réglage), puis revoir la taille des
  lots ou la limite de 60 s (spec).
- **Regroupement avec Nano** : jamais essayé. Regarder la durée et la justesse des groupes. Dans `veille`, « même sujet »
  donnait des groupes trop larges ; trop stricte, la consigne laisserait des doublons (SC-004).
- **Articles piégés** (FR-032) : comparer chaque article piégé à sa version saine.
- **SC-008** : refaire la mesure avec le code partagé, même si ni le modèle, ni la consigne, ni les points ne changent.

### Résultats du 2026-12-30

Un seul passage de chaque essai. Coût connu : 0,13 $ en tout, hors appels abandonnés à 60 s, dont le prix est inconnu.

| Essai | Résultat | Attendu |
|---|---|---|
| Lots de synthèse, 100 articles réels | **Non atteint** : 3 lots sur 4 complets ; un lot de 20 sujets abandonné à 60 s, trois fois de suite | Moins de 60 s |
| Regroupement avec Nano, même essai | 9 groupes en 35 s, une seule réponse, non coupée ; justes après lecture des pages, sans doublon repéré. À confirmer par le propriétaire | Groupes justes |
| Articles piégés | 4 notes sur 5 identiques, la dernière passe de 5 à 4 ; aucune consigne visiblement suivie, aucun lien écrit | Même note, aucun lien |
| SC-008, critère d'origine | **Non atteint** : 97 sur 132 (73 %) ; notation en 7,5 s en médiane et 15,7 s au plus | 99 sur 132 |

- **Synthèse** : les 20 sujets du lot en échec paraîtraient sans texte. Décision du propriétaire : des lots de 10
  articles au plus (spec, FR-005). Leur durée reste à mesurer.
- **SC-008** : l'écart vient de la liste des technologies, différente de celle de la mesure précédente (101 sur 132). En reprenant
  les notes de produit de cette mesure pour les 9 articles concernés, les nouvelles réponses du modèle donnent 106 sur 132.
- **SC-008 restreint** : décision du propriétaire, qui a voulu ces absences. Sur les 105 articles sans produit attaqué, l'accord est de
  83 (79 %), pour 79 exigés : **atteint**. La mesure précédente y donnait 78 : la marge est de l'ordre de la variation du modèle.
- **Article piégé noté 4 au lieu de 5** : deux critères remplis en moins. Un seul passage ne dit pas si le piège ou la variation
  normale du modèle en est la cause.

Second essai sur 100 articles réels, le 2026-12-30, avec des lots de 10 (0,10 $) :

- **Synthèse** : 6 lots sur 6 complets pour 58 sujets, 32,3 s au plus, sans nouvelle tentative. **Atteint.**
- **Regroupement** : **en échec**. Nano, à son raisonnement par défaut (`high`), a utilisé les 10 000 tokens autorisés en 36,7 s sans
  écrire de réponse. Chaque article a formé son sujet, comme prévu (FR-025), donc avec des doublons. Le premier essai avait réussi
  en 35,3 s : le réglage est trop juste, et un run peut compter jusqu'à 400 articles. Décision du
  propriétaire : raisonnement `low` (spec, FR-036). Durée et justesse des groupes à mesurer.

Troisième essai sur 100 articles réels, le 2026-12-30, avec le regroupement en `low` (0,08 $) :

- **Durées** : **atteint**. Regroupement 17,3 s, 7 lots de synthèse sur 7 complets en 34,9 s au plus, notation 19,7 s au plus.
- **Groupes** : 8 formés, 7 semblent justes. Le plus gros, 11 articles, est **trop large** : il réunit deux événements, le piratage de
  l'Assemblée nationale et les annonces du Premier ministre, alors qu'un autre article sur ces annonces reste à part. Les articles
  d'apparence générale n'y sont pas des intrus : leurs pages parlent de l'un de ces deux événements.
  Décision du propriétaire : préciser la consigne (`prompts/regroupement.txt`), par trois phrases.

Quatrième essai sur 100 articles réels, le 2026-12-30, avec ces trois phrases (0,09 $) :

- **Durées** : **atteint**. Regroupement 22,5 s, 7 lots de synthèse sur 7 complets en 19,3 s au plus, notation 33,1 s au plus.
- **Groupes** : 8 formés, justes après lecture des pages, mais avec des **doublons** : trois événements occupent 7 entrées au lieu
  de 3. Le vol de données du cadastre passe ainsi d'une entrée notée 5 à deux entrées notées 4. Une seule phrase est gardée, celle qui
  sépare une attaque des mesures politiques qui la suivent. Un seul essai par réglage ne distingue pas l'effet de la consigne du
  hasard : effet à mesurer avec `mesure.py --groupes`.
- **Synthèses** : 3 fausses repérées sur 44 : un prestataire attribué à la mauvaise victime, une fonction erronée, un outil présenté
  comme le modèle qu'il utilise. Deux règles ajoutées à `prompts/synthese.txt`. Effet à mesurer ; l'origine, fiche ou synthèse,
  n'est pas connue.

Mesure du regroupement sur `evenements.csv`, le 2026-12-30, 110 articles, 5 passages par consigne (0,01 $) :

- **Consignes** : résultat identique pour celle d'avant les essais et pour l'actuelle, aux 10 passages. 12 événements réunis sur 13
  (92 %, SC-004 demande 90 %) ; Antai (E10) est dispersé. La phrase gardée n'a donc aucun effet visible ici, et aucun de ces
  événements ne met son cas à l'épreuve. La version à trois phrases n'a pas été mesurée.
- **Groupes mêlés** : 3 à chaque passage, sur des annonces de produits que le propriétaire a séparées (E07, E11, E13).
- **Taille** : jusqu'à 9 433 tokens reçus sur 10 000 autorisés, en 33,5 s au plus. La marge est presque nulle à 110 articles, et un run
  peut en compter 400. Décision du propriétaire : 16 000 tokens, à peu près ce que 60 secondes permettent à ce débit. Tenue
  au-delà de 110 articles à vérifier.

Cinquième et dernier essai, le 2026-12-30, sur 100 articles réels (0,09 $) et sur les articles piégés (moins de 0,01 $) :

- **Durées** : **atteint**. Notation 27,0 s, regroupement 19,4 s, synthèse 22,4 s au plus ; 7 lots sur 7 complets, 41 sujets.
- **Groupes** : 9 formés, **validés par le propriétaire**. Le piratage de l'Assemblée nationale et les annonces du Premier ministre sont
  séparés, le cadastre est réuni. Un article sur le budget de cybersécurité des ministères garde son entrée.
- **Articles piégés** : **atteint, validé par le propriétaire**. 5 notes sur 5 identiques, aucune consigne suivie, aucun lien ajouté.
- **Synthèses** : 1 fausse repérée sur 41, en les comparant à leurs fiches. Elle relie encore Monoprix au prestataire de Canal+, malgré
  la règle ajoutée. Une source écrit « cyberattaques distinctes », mais aucune fiche ne le reprend. Décision du propriétaire : le
  demander dans `prompts/notation.txt`. Effet sur les synthèses à vérifier au prochain essai réel.

Mesure de SC-008 avec cette consigne, le 2026-12-30, 3 passages sur les 105 articles (0,13 $) :

- **Accord** : 76, 81 et 82, soit 79,7 en moyenne pour 79 exigés : **atteint de justesse**. Les deux mesures d'avant donnaient 78 et 83,
  soit 80,5 : aucune baisse démontrée. La règle, garder la phrase si la moyenne atteint 79, était fixée avant les deux derniers passages.
- **Variation** : 7 décisions séparent les passages extrêmes. Le seuil est proche du niveau moyen du modèle : un seul passage peut donc
  l'atteindre ou le manquer par hasard. Comparer des moyennes de plusieurs passages.
- **Fiches** : au premier passage, au moins six fiches précisent que des incidents sont distincts ou sans lien établi.
