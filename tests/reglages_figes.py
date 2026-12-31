"""Réglages figés pour les tests : ajuster `reglages.py` ne doit pas les faire échouer, car ils passent avant chaque digest.

Chargé par `flux.py`, dont tous les tests dépendent. Un test qui a besoin d'une nouvelle valeur l'ajoute ici.
`ROLES` n'y est pas : les tests utilisent leurs propres modèles (`faux_llm.py`).
"""

from datetime import timedelta

import reglages

FIGES = {
    # Collecte (spec 001)
    "FENETRE": timedelta(hours=72), "ARTICLES_PAR_SOURCE": 50, "ARTICLES_PAR_RUN": 400, "DELAI_SOURCE": 15, "LECTURES_SIMULTANEES": 10,
    "JOURS_MEMOIRE": 14, "ECHECS_ABANDON": 3, "ECHECS_PROPRES_MAX": 5, "JOURS_DEFAILLANTE": 3, "JOURS_MUETTE": 30,
    "PARAMETRES_SUIVI": r"utm_.*|fbclid|gclid|mc_cid|mc_eid|xtor",
    # Notation et synthèse (spec 002)
    "POINTS": {"sujet_ia": 2, "incident_france": 2, "obligation": 2, "mouvement": 2, "risque": 1, "chiffre": 1, "effet_limite": -1,
               "promotion": -3},
    "POINTS_ACTION": {"aucune": 0, "a_prevoir": 1, "immediate": 2}, "PALIERS": ((5, 5), (3, 4), (2, 3), (1, 2)),
    "NOTE_PRODUIT_SUIVI": 5, "NOTE_PRODUIT": 2, "NOTE_SANS_STRATEGIE": 4, "RELEVEMENTS": ((4, 2), (2, 1)), "NOTE_REGROUPEMENT": 2,
    "NOTE_MIN": 4, "FICHE": {"essentiel": 300, "consequence": 200, "faits": 500}, "RESUME_MAX": 1_000, "TEXTE_MAX": 12_000,
    "ARTICLES_SYNTHESE": 140, "ARTICLES_PAR_LOT": 10, "JOURS_SUJETS": 14, "PAGES_SIMULTANEES": 10, "DELAI_PAGE": 15,
    "PAGE_MAX": 3_000_000, "FIN_PAGES": timedelta(minutes=8), "RESSEMBLANCE_MIN": 0.10, "APPELS_SIMULTANES": 10, "DELAI_APPEL": 60,
    "TENTATIVES_APPEL": 2, "TENTATIVES_RUN": 20, "ATTENTES": (2, 8), "ATTENTE_MAX": 60, "FIN_NOTATION": timedelta(minutes=20),
    "FIN_APPELS": timedelta(minutes=25), "DEPENSE_MAX": 1,
    # Publication et exploitation (specs 003 et 004)
    "ADRESSE_SITE": "https://julienoh.github.io/super_rss/", "ADRESSE_FLUX": "https://julienoh.github.io/super_rss/feed.xml",
    "DEBUT_JOURNEE": timedelta(hours=6), "JOURS_SILENCE": 2, "RUNS_CITES": 5, "JOURS_RUNS": 30, "SITE": "site", "JOURNAUX": "journaux",
}
vars(reglages).update(FIGES)
