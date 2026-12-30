"""Un run complet : contrôles, collecte, évaluation, journal, bulletin et état (spec 004). Voir contracts/execution.md."""

import logging
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import audit
import notation
import publication
import reglages
import resultat
import sujets
from collecte import collecter, lire_sources
from etat import charger, cloturer, enregistrer
from llm import Appels, AppelsArretes
from resultat import DEGRADE, ECHEC, PUBLIE

RACINE = Path(__file__).parent
journal = logging.getLogger("run")


def maintenant():
    return datetime.now(timezone.utc)


def situer(erreur):
    """Type et emplacement seulement : les journaux sont publics, et le message pourrait contenir un secret."""
    appels = [f"{Path(a.filename).name}:{a.lineno}" for a in traceback.extract_tb(erreur.__traceback__)]
    return f"{type(erreur).__name__}, {' > '.join(appels)}"


def transmettre(nom, valeur):
    """Une valeur pour la suite du workflow."""
    if chemin := os.environ.get("GITHUB_OUTPUT"):
        with open(chemin, "a", encoding="utf-8") as f:
            f.write(f"{nom}={valeur}\n")


def utile(etat, moment):
    """La journée, de 6 h à 6 h, attend-elle encore son digest (FR-016) ?"""
    return not any(r["resultat"] != ECHEC and publication.journee(datetime.fromisoformat(r["date"])) == publication.journee(moment)
                   for r in etat.get("runs", []))


def evaluer(bilan, etat, appels):
    """Remplit le bilan au fur et à mesure ; renvoie le résultat du run, même interrompu."""
    try:
        technologies = notation.lire_technologies(os.environ.get("TECHNOLOGIES_SUIVIES"))
        bilan.technologies = len(technologies)
        appels.verifier()
        if appels.arret:
            raise AppelsArretes(appels.arret)
        sources = lire_sources(RACINE / "sources.opml")
        debut = time.monotonic()
        bilan.collecte = collecter(sources, etat, bilan.debut)
        bilan.duree_collecte = time.monotonic() - debut
        bilan.evaluation = sujets.evaluer(bilan.collecte.articles, etat, technologies, appels, bilan.debut)
        return resultat.determiner(bilan.collecte, bilan.evaluation)
    except Exception as e:
        r = resultat.interrompu(e)
        journal.error("run interrompu, %s : %s", r.cause, r.detail or situer(e))
        return r


def publier(bilan, etat):
    """Clôture l'état et écrit tous les fichiers, etat.json en dernier : sans lui, rien n'est enregistré."""
    r, e = bilan.resultat, bilan.evaluation
    if bilan.collecte:
        bilan.abandonnes = cloturer(etat, bilan.collecte, e.traites if e else [], e.echecs if e else {}, r.valeur == ECHEC, bilan.debut)
    try:
        nom, page = audit.composer_journal(bilan, maintenant())
    except Exception as erreur:  # le bulletin ne doit pas dépendre du journal
        journal.error("journal impossible à produire : %s", situer(erreur))
        nom = page = ""

    prix, partiel = audit.additionner(bilan.appels)
    bulletin = ""
    if r.valeur in (PUBLIE, DEGRADE):
        bulletin = publication.composer_bulletin(e.sujets, r, bilan.collecte, bilan.debut,
                                                 (audit.adresse_journal(nom), audit.montant(prix, partiel)) if nom else None)
        sujets.memoriser(etat, e.sujets, bilan.debut)
    execution = "{GITHUB_SERVER_URL}/{GITHUB_REPOSITORY}/actions/runs/{GITHUB_RUN_ID}".format_map(os.environ) if "GITHUB_RUN_ID" in os.environ else ""
    publication.suivre(etat, r, bilan.debut, bulletin, audit.adresse_journal(nom) if nom else execution)
    etat["runs"][-1] |= {"notes": sum(n.etat == "noté" for n in e.notations) if e else 0,
                         "retenus": sum(len(s.nouveaux) for s in e.sujets) if e else 0,
                         "prix": round(prix, 6), "partiel": partiel} | ({"journal": nom} if nom else {})

    site = RACINE / reglages.SITE
    journaux = site / reglages.JOURNAUX
    journaux.mkdir(parents=True, exist_ok=True)
    if nom:
        (journaux / nom).write_text(page, encoding="utf-8")
    audit.purger(journaux, bilan.debut)
    (site / "index.html").write_text(audit.composer_liste(etat["runs"]), encoding="utf-8")
    publication.ecrire_flux(etat, site / "feed.xml", bilan.debut)
    enregistrer(etat, RACINE / "etat.json")
    transmettre("resultat", r.valeur)
    journal.info("résultat : %s %s %s", r.valeur, r.cause, r.detail)


def lancer(debut):
    appels = Appels(os.environ.get("OPENROUTER_API_KEY", ""), debut)
    bilan = audit.Bilan(debut, os.environ.get("GITHUB_EVENT_NAME") == "schedule", appels.detail)
    capture = audit.Capture(bilan.erreurs, appels.cle)
    logging.getLogger().addHandler(capture)
    try:
        etat = charger(RACINE / "etat.json")
        bilan.resultat = evaluer(bilan, etat, appels)
        publier(bilan, etat)
    finally:
        logging.getLogger().removeHandler(capture)


def main(commande=""):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if commande == "creneau":
        transmettre("utile", "oui" if utile(charger(RACINE / "etat.json"), maintenant()) else "non")
        return
    try:
        lancer(maintenant())
    except Exception as e:
        journal.error("rien n'est enregistré : %s", situer(e))
        sys.exit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
