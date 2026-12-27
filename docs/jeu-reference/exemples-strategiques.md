# Exemples d'entrées stratégiques

Dix entrées au format visé (spec 002, FR-037 à FR-039 ; spec 003, FR-005 et FR-026), tirées d'articles du jeu de
référence déjà notés par le propriétaire. Elles fixent ce qu'on attend du modèle.

**Écrites à la main avec Claude Code, le 2026-12-27**, d'après le texte des pages : elles valident le format, pas la
qualité du futur modèle.

Lecture : la première ligne est le titre, seul visible à l'ouverture du bulletin. Le reste apparaît au clic. La ligne
« Conséquence explicite » n'existe que si l'article l'écrit.

## Obligation ou échéance

### R42 — Le Monde Informatique

> **5/5 - Identité européenne : banques, télécoms, énergie et transports concernés dès fin 2027**
>
> Certains acteurs privés de ces secteurs devront accepter le portefeuille d'identité européen (eIDAS 2), avec une
> échéance à partir de fin 2027. En France, sa mise à disposition est envisagée courant 2027.
>
> Conséquence explicite : anticiper de nouveaux mécanismes d'authentification, adapter les interfaces et vérifier la
> conformité des systèmes.
>
> Conséquence déduite IA : demander à vos fournisseurs d'authentification s'ils accepteront ce portefeuille, y compris
> ceux des autres États membres.

## Risque pour l'entreprise

### R09 — CSO Online

> **5/5 - Ivanti ITSM piraté : tous les identifiants confiés à la plateforme sont à changer**
>
> Des attaquants ont accédé à la base où Ivanti ITSM conserve les identifiants d'intégration de ses clients, puis à des
> environnements Microsoft 365. Des centaines de clients signalent des tentatives d'exploitation. Le service cloud est
> suspendu, sans date de retour.
>
> Conséquence explicite : changer tous les identifiants, d'abord ceux de la messagerie et de la gestion des accès, et
> exporter les journaux de connexion, parfois gardés 7 jours seulement.
>
> Conséquence déduite IA : recenser les autres services cloud qui détiennent un accès permanent à votre messagerie ou à
> votre annuaire.

### R40 — CSO Online

> **4/5 - Panne d'Azure : un scan de sécurité interne de Microsoft en est la cause**
>
> Un contrôle autorisé a déclenché un défaut latent et rendu une partie d'Azure Storage indisponible dans plusieurs
> régions, les 13 et 14 décembre. Key Vault, Kubernetes, SQL Database et Azure Backup ont aussi été touchés. Le correctif
> définitif est attendu en avril 2027.
>
> Conséquence déduite IA : vérifier que votre plan de continuité couvre une panne d'Azure dans plusieurs régions à la
> fois, sauvegardes comprises.

### R103 — Journal du Net

> **4/5 - IA de réunion : un hébergement en France n'écarte pas toujours le Cloud Act**
>
> Certains outils stockent les fichiers en France, mais confient le traitement par l'IA à un fournisseur américain soumis
> au Cloud Act. Autre risque : plusieurs suites affichent des scores de « sentiment » des participants, alors que l'AI Act
> interdit de déduire les émotions au travail.
>
> Conséquence explicite : exiger la liste nominative de tous les sous-traitants et, si possible, choisir le moteur d'IA
> selon la sensibilité du dossier.
>
> Conséquence déduite IA : recenser les outils de transcription déjà utilisés et y désactiver l'analyse des émotions.

## Mouvement d'un acteur

### R15 — TechCrunch

> **5/5 - Nadella accuse les labos d'IA de faire payer la défense contre leurs propres modèles**
>
> Le PDG de Microsoft leur reproche de créer une crise de cybersécurité, puis d'en tirer profit. Il voudrait que les
> défenseurs accèdent aux modèles de pointe au coût du calcul. Microsoft tire pourtant des milliards de revenus d'OpenAI.
>
> Conséquence explicite : selon Nadella, une entreprise risque de devoir payer plus à chaque nouveau modèle, pour rester
> aussi protégée que la veille.
>
> Conséquence déduite IA : prévoir une hausse du budget de cyberdéfense et négocier des prix qui ne dépendent pas du
> nombre de tokens.

### R23 — TechCrunch

> **5/5 - OpenAI assouplit les limites de ses modèles pour les équipes de sécurité agréées**
>
> GPT-6.2 Cyber, réservé à certaines équipes du programme Daybreak Red, aide à simuler des attaques, ce que GPT-6.3 Astra
> refuse en général. OpenAI veut aussi ouvrir Daybreak Blue, son niveau de base, à d'autres organisations. Le prix n'est
> pas connu ; lors d'un test, le modèle a consommé deux fois plus de tokens qu'Astra.
>
> Conséquence déduite IA : étudier une candidature à Daybreak, pour vous ou votre prestataire de tests d'intrusion, et
> demander le prix avant de s'engager.

### R10 — ZDNet France

> **4/5 - SAP veut racheter Pigment pour garder la main sur la décision face aux agents d'IA**
>
> L'éditeur est en négociations exclusives, pour 3 milliards de dollars selon CNBC. Le danger pour lui : que des agents
> tiers exploitent les données de son ERP et réduisent ses produits à du stockage. L'abonnement par utilisateur est lui
> aussi fragilisé.
>
> Conséquence explicite : Pigment sera étroitement relié à SAP Business Data Cloud et à l'assistant Joule.
>
> Conséquence déduite IA : clients de Pigment, demander des garanties sur l'ouverture aux autres ERP avant tout
> renouvellement.

## Chiffre ou retour d'expérience

### R25 — ZDNet France

> **4/5 - Société Générale : 18 mois pour mettre en production son premier agent d'IA**
>
> La banque veut réduire de moitié le délai de ses projets d'IA et vise 350 M€ de valeur en 2029, avec plus de 800
> initiatives. Elle construit sa propre plateforme d'agents, en grande partie sur Azure, et privilégie les modèles
> d'Anthropic.
>
> Conséquence déduite IA : chiffrer le socle commun (supervision en temps réel, reprise par un humain, suivi des coûts)
> avant de promettre un délai pour un premier agent.

### R126 — ZDNet France

> **5/5 - Écrits par l'IA : 27 % des professionnels font moins confiance à l'e-mail reçu**
>
> Corriger un document bâclé par l'IA prend en moyenne deux heures, selon BetterUp Labs et Stanford. Des dirigeants
> reviennent aux notes vocales, et un éditeur de presse transmet les transcriptions de ses réunions à ses agents d'IA, avec
> de meilleurs résultats.
>
> Conséquence explicite : limiter par une règle interne la rédaction par l'IA, comme l'a fait Polarsteps.
>
> Conséquence déduite IA : mesurer aussi le temps de relecture imposé aux collègues, pas seulement le temps gagné à
> rédiger.

## Sans élément stratégique

### R130 — BleepingComputer

Noté 3, cet article serait archivé et ne paraîtrait pas. Il montre la forme d'une entrée sans élément stratégique : une
phrase, sans conséquence. Retenu, un tel article aurait une note de 4 au plus et viendrait en fin de liste.

> **3/5 - Archetyp : neuf ans de prison pour le fondateur de la place de marché de drogue**
>
> Un tribunal de Francfort a aussi ordonné la confiscation d'environ 176 M€ ; le jugement n'est pas définitif.

## Ce que ces exemples apprennent

- **Position dans le texte** : dans les neuf premiers articles, la phrase qui prouve l'élément stratégique se trouve entre
  9 % et 86 % du texte, sans endroit privilégié. Lire seulement le début ne suffit donc pas.
- **Limite de texte** : cette phrase est toujours avant 6 000 caractères. Un seul élément repris ici est plus loin : les
  transcriptions transmises aux agents d'IA, dans R126.
- **Conséquence explicite** : absente de trois articles sur neuf (R23, R25 et R40).
