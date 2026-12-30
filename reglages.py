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
