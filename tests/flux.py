"""Faux flux et faux téléchargement, communs aux tests."""

import time
from datetime import datetime, timedelta, timezone
from html import escape

import reglages_figes  # noqa: F401 : fige les réglages pour tous les tests
from collecte import Source

MAINTENANT = datetime(2026, 12, 30, 5, 17, tzinfo=timezone.utc)


def il_y_a(**duree):
    return MAINTENANT - timedelta(**duree)


def article(titre="Titre", lien="https://exemple.org/a", date=il_y_a(hours=1), resume="Résumé"):
    """`date` : une date, un texte brut à écrire tel quel, ou None."""
    return {"titre": titre, "lien": lien, "date": date, "resume": resume}


def rss(*articles):
    def balise(nom, valeur):
        return f"<{nom}>{escape(valeur)}</{nom}>" if valeur else ""

    def date(valeur):
        return valeur.strftime("%a, %d %b %Y %H:%M:%S GMT") if isinstance(valeur, datetime) else valeur

    items = "".join(
        f"<item>{balise('title', a['titre'])}{balise('link', a['lien'])}{balise('pubDate', date(a['date']))}"
        f"{balise('description', a['resume'])}</item>" for a in articles)
    return f'<rss version="2.0"><channel><title>Flux</title>{items}</channel></rss>'.encode()


def sources(*noms):
    return [Source(nom, f"https://{nom}.org/rss") for nom in noms]


def reponses(attentes=None, **flux):
    """Faux `telecharger` : nom de source → contenu (bytes) ou erreur (str) ; `attentes` : nom → secondes."""
    def telecharger(adresse, delai):
        nom = adresse.removeprefix("https://").removesuffix(".org/rss")
        time.sleep((attentes or {}).get(nom, 0))
        reponse = flux[nom]
        return (reponse, "") if isinstance(reponse, bytes) else (b"", reponse)
    return telecharger
