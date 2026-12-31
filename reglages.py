"""Valeurs réglables, à un seul endroit (spec 004, US4)."""

from datetime import timedelta

FENETRE = timedelta(hours=72)  # recul avant la dernière lecture réussie d'une source (spec 001, FR-004)
ARTICLES_PAR_SOURCE = 50  # articles transmis au plus par source et par run (spec 001, FR-010)
ARTICLES_PAR_RUN = 400  # articles transmis au plus par run, donc appels de notation (spec 001, FR-010)
DELAI_SOURCE = 15  # secondes d'attente au plus pour chaque source (spec 001, FR-003)
LECTURES_SIMULTANEES = 10  # sources lues en même temps (spec 001, FR-015)
JOURS_MEMOIRE = 14  # jours de mémoire d'un article après sa dernière apparition (spec 001, FR-006)
ECHECS_ABANDON = 3  # notations en échec avant d'abandonner un article (spec 001, FR-008)
ECHECS_PROPRES_MAX = 5  # au-delà, un run en échec les attribue au service et ne les compte pas (spec 001, FR-009)
JOURS_DEFAILLANTE = 3  # jours sans lecture réussie avant de signaler une source en erreur (spec 001, FR-012)
JOURS_MUETTE = 30  # jours sans article au-delà desquels une source est muette (spec 001, FR-013)
PARAMETRES_SUIVI = r"utm_.*|fbclid|gclid|mc_cid|mc_eid|xtor"  # ignorés pour identifier un article (spec 001, FR-016)

# --- Notation et synthèse (spec 002) ---

ROLES = {  # un modèle par rôle (spec 002, FR-015) ; tailles en tokens, raisonnement « » : défaut du modèle (FR-036)
    "notation": {"modele": "mistralai/mistral-5-nano", "raisonnement": "low", "reponse": 1_500, "budget_raisonnement": 8_000},
    "regroupement": {"modele": "mistralai/mistral-5-nano", "raisonnement": "low", "reponse": 2_000, "budget_raisonnement": 14_000},
    "synthese": {"modele": "deepseek/deepseek-v4-pro", "raisonnement": "none", "reponse": 6_000, "budget_raisonnement": 0},
}

POINTS = {"sujet_ia": 2, "incident_france": 2, "obligation": 2, "mouvement": 2, "risque": 1, "chiffre": 1,
          "effet_limite": -1, "promotion": -3}  # points de chaque critère rempli (spec 002, FR-001)
POINTS_ACTION = {"aucune": 0, "a_prevoir": 1, "immediate": 2}  # points du critère « Action » (spec 002, FR-001)
PALIERS = ((5, 5), (3, 4), (2, 3), (1, 2))  # (points au moins, note) ; en dessous, la note est 1 (spec 002, FR-001)
NOTE_PRODUIT_SUIVI = 5  # faille d'une technologie suivie (spec 002, FR-041)
NOTE_PRODUIT = 2  # faille d'un autre produit (spec 002, FR-041)
NOTE_SANS_STRATEGIE = 4  # note maximale sans élément stratégique (spec 002, FR-037)
RELEVEMENTS = ((4, 2), (2, 1))  # (sources distinctes au moins, points de note ajoutés au sujet) (spec 002, FR-042)
NOTE_REGROUPEMENT = 2  # note minimale pour être regroupé : 1, même relevé, resterait sous le seuil (spec 002, FR-006)
NOTE_MIN = 4  # note minimale d'un sujet pour paraître (spec 002, FR-002)

FICHE = {"essentiel": 300, "consequence": 200, "faits": 500}  # caractères au plus par champ (spec 002, FR-033)
RESUME_MAX = 1_000  # caractères du résumé du flux qui remplace une fiche absente (spec 002, cas limites)
TEXTE_MAX = 12_000  # caractères du texte d'un article transmis à la notation (spec 002, FR-020)

ARTICLES_SYNTHESE = 140  # nouveaux articles synthétisés au plus par run (spec 002, FR-011)
ARTICLES_PAR_LOT = 10  # articles au plus par appel de synthèse, donc par sujet (spec 002, FR-005)
JOURS_SUJETS = 14  # jours de mémoire d'un article paru dans un bulletin (spec 002, FR-027)

PAGES_SIMULTANEES = 10  # pages lues en même temps (spec 002, FR-022)
DELAI_PAGE = 15  # secondes au plus par page, extraction comprise (spec 002, FR-022)
PAGE_MAX = 3_000_000  # octets au plus par page, avant et après décompression (spec 002, FR-022)
FIN_PAGES = timedelta(minutes=8)  # aucune page commencée ensuite, depuis le début du run (spec 002, FR-022)
RESSEMBLANCE_MIN = 0.10  # part commune avec le texte de contrôle, sous laquelle l'extraction est rejetée (spec 002, FR-021)

APPELS_SIMULTANES = 10  # appels LLM en même temps (spec 002, FR-019)
DELAI_APPEL = 60  # secondes d'attente au plus par appel (spec 002, FR-012)
TENTATIVES_APPEL = 2  # nouvelles tentatives au plus par appel (spec 002, FR-014)
TENTATIVES_RUN = 20  # nouvelles tentatives au plus par run (spec 002, FR-014)
ATTENTES = (2, 8)  # secondes avant chaque nouvelle tentative (spec 002, FR-014)
ATTENTE_MAX = 60  # si le service demande d'attendre plus, l'appel est abandonné (spec 002, FR-014)
FIN_NOTATION = timedelta(minutes=20)  # aucune notation lancée ensuite, depuis le début du run (spec 002, FR-018)
FIN_APPELS = timedelta(minutes=25)  # aucun appel lancé ensuite, depuis le début du run (spec 002, FR-018)
DEPENSE_MAX = 1  # dollars au plus par run (spec 002, FR-043)

# --- Publication et alertes (spec 003) ---

ADRESSE_SITE = "https://julienoh.github.io/super_rss/"  # accueil du site : la liste des runs (spec 003, FR-024)
ADRESSE_FLUX = ADRESSE_SITE + "feed.xml"  # à ne plus changer : il faudrait se réabonner (spec 003, FR-001)
DEBUT_JOURNEE = timedelta(hours=6)  # une journée va de 6 h à 6 h, heure de Paris (spec 004, FR-016)
JOURS_SILENCE = 2  # journées sans bulletin avant l'alerte de silence (spec 003, FR-025)
RUNS_CITES = 5  # derniers runs cités au plus dans l'alerte de silence (spec 003, FR-025)
JOURS_RUNS = 30  # jours de conservation des runs et de leurs journaux (spec 004, FR-010)
SITE = "site"  # dossier mis en ligne : flux et liste des runs (spec 004, FR-005)
JOURNAUX = "journaux"  # sous-dossier du site : un journal par run (spec 004, FR-008)
