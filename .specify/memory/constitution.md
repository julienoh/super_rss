# Constitution du projet super_rss

super_rss lit des flux RSS, évalue les articles avec un LLM et publie un digest en français dans un
flux RSS. Il succède au projet `veille` et en garde les garanties, avec moins de code.

## Core Principles

### I. Zéro infrastructure (NON NÉGOCIABLE)

- Le pipeline MUST fonctionner uniquement avec GitHub (Actions et Pages) et des API appelées à la
  demande.
- Aucune évolution ne MUST exiger un serveur, une base de données ou un service permanent.
- L'état conservé entre deux runs MUST tenir dans des fichiers versionnés dans le dépôt.

**Raison** : une seule personne maintient le projet, sans temps d'administration.

### II. Indépendance du modèle (NON NÉGOCIABLE)

- Le code et les prompts MUST raisonner en rôles (filtrage, regroupement, synthèse), jamais en modèle.
- Changer de modèle MUST se faire par la seule configuration.
- OpenRouter est l'unique fournisseur. En changer MUST ne toucher qu'un seul module.
- Une réponse de LLM est une donnée non fiable : elle MUST être validée avant usage.

**Raison** : les modèles et les tarifs changent plus vite que le pipeline. OpenRouter donne accès aux
modèles de nombreux éditeurs ; un second fournisseur ajouterait du code sans usage réel.

### III. Coût plafonné (NON NÉGOCIABLE)

- Le nombre d'appels LLM d'un run et la taille de chaque réponse MUST être bornés.
- Le plafond d'articles MUST s'appliquer avant le premier appel payant.
- Les nouvelles tentatives MUST être bornées, par appel et par run.
- Une erreur qui condamne les appels suivants (crédits épuisés, clé refusée) MUST arrêter les appels.

**Raison** : ni un pic de volume ni une boucle d'erreurs ne doit produire de facture imprévue.

### IV. Aucune panne silencieuse (NON NÉGOCIABLE)

- Un run qui n'a pas rempli sa fonction pour une raison technique MUST être signalé en échec.
- « Rien de pertinent » et « rien n'a pu être évalué » MUST être deux résultats distincts.
- Une source inaccessible, illisible ou durablement muette MUST être visible.
- Toute erreur absorbée pour laisser le run continuer MUST être journalisée avec sa cause.

**Raison** : du 7 novembre au 20 décembre 2026, `veille` n'a rien produit, faute de crédits LLM,
alors que ses runs s'affichaient en succès.

### V. Aucun article perdu en silence (NON NÉGOCIABLE)

- Un article MUST NOT être marqué comme traité avant son état final : archivé, publié, ou écarté par
  une règle documentée et journalisée.
- Un échec technique n'est pas un état final : l'article MUST rester éligible au run suivant tant
  qu'il est dans son flux et dans la fenêtre de collecte.
- Un run en échec MUST NOT modifier la mémoire des articles traités ni avancer la fenêtre.
- Tout report MUST être journalisé, article par article, au moment où il a lieu.

**Limite acceptée** : un article reporté est définitivement écarté s'il quitte son flux ou sort de la
fenêtre avant d'être repris. Aucune file d'attente ne le conserve ; son dernier report en est la trace.

### VI. Simplicité

- Une exigence MUST être servie par le mécanisme le plus simple qui la satisfait.
- Tout état persistant, tout compteur et toute dépendance MUST avoir un usage réel, cité dans le plan.
- Le code MUST NOT traiter un cas que les règles du pipeline rendent impossible.
- Une information MUST NOT être stockée ou demandée au LLM si elle se déduit d'une autre.
- Chaque étape du pipeline MUST être lisible et testable séparément.
- Du code de migration MUST être retiré une fois la migration faite.

**Raison** : dans `veille`, environ un quart du code servait des cas impossibles, des doublons
d'information ou des migrations terminées. En cas de conflit, les principes I à V priment.

## Contraintes du projet

- Le digest MUST rester un flux RSS lisible par un lecteur standard, à une adresse stable.
- Un unique fichier de sources MUST faire foi pour les flux suivis.
- Le dépôt est public : aucun secret ni donnée personnelle ne MUST y figurer, journaux compris.
- Les contenus issus des flux et des LLM MUST être neutralisés avant publication.
- Les prompts MUST rester séparés du code d'orchestration.

## Flux de travail et contrôles qualité

- Toute évolution de comportement MUST partir d'une spec. Une correction mineure, une mise à jour de
  source ou un ajustement de prompt peut s'en dispenser.
- Une spec MUST NOT dépasser 6 user stories ; au-delà, elle est découpée.
- Chaque plan MUST vérifier sa conformité aux six principes.
- Les règles liées aux principes III, IV et V MUST être couvertes par des tests automatisés, sans
  réseau ni LLM réel, et ces tests MUST réussir avant tout run de production.
- Chaque information MUST avoir un seul document de référence, vers lequel les autres renvoient :

| Document | Contenu de référence |
|---|---|
| `specs/` | Comportement attendu et choix techniques |
| `README.md` | Présentation, installation, exploitation ; 250 lignes au plus |
| `CHANGELOG.md` | Historique des changements et des amendements |
| `MEMORY.md` | Travaux en cours et questions ouvertes uniquement |

## Governance

- Cette constitution prévaut sur les autres documents du projet.
- Un amendement MUST être validé par le propriétaire du dépôt et motivé dans `CHANGELOG.md`.
- Versionnement sémantique : MAJOR pour un principe retiré ou redéfini, MINOR pour un ajout, PATCH
  pour une clarification.
- Une dérogation MUST être écrite dans le plan concerné, avec sa justification et sa durée.

**Version**: 1.0.1 | **Ratified**: 2026-12-21 | **Last Amended**: 2026-12-22
