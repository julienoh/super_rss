"""État conservé entre deux runs : lecture, clôture du run, écriture d'etat.json (spec 001)."""

import json
import logging
import os
from datetime import date
from pathlib import Path

import reglages
from collecte import empreinte, jour

journal = logging.getLogger("etat")


def charger(chemin):
    try:
        etat = json.loads(Path(chemin).read_text(encoding="utf-8"))
        if isinstance(etat, dict):
            return etat
        journal.error("%s illisible, état vide : ce n'est pas un objet JSON", chemin)
    except FileNotFoundError:
        journal.info("%s absent, état vide", chemin)
    except (OSError, ValueError) as e:
        journal.error("%s illisible, état vide : %s", chemin, e)
    return {}


def enregistrer(etat, chemin):
    temporaire = f"{chemin}.tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump(etat, f, ensure_ascii=False, indent=1)
    os.replace(temporaire, chemin)


def cloturer(etat, collecte, traites, echecs, en_echec, maintenant):
    aujourd_hui = jour(maintenant)
    sources, memoire, compteurs = (etat.setdefault(cle, {}) for cle in ("sources", "traites", "echecs"))

    comptes = [i for i, propre in echecs.items() if propre or not en_echec]
    if en_echec and len(comptes) > reglages.ECHECS_PROPRES_MAX:
        comptes = []
    abandonnes = []
    for i in comptes:
        nombre = compteurs.get(i, {}).get("nombre", 0) + 1
        compteurs[i] = {"nombre": nombre, "vu": aujourd_hui.isoformat()}
        if nombre == reglages.ECHECS_ABANDON:
            abandonnes.append(i)
            journal.warning("article abandonné après %d échecs : %s", nombre, i)

    for bilan in collecte.sources:
        if not bilan.erreur:
            fiche = sources.setdefault(bilan.source.adresse, {})
            fiche["dernier_article"] = bilan.dernier_article.isoformat()
            if not en_echec:
                fiche["derniere_lecture"] = maintenant.isoformat()
    for adresse in sources.keys() - {bilan.source.adresse for bilan in collecte.sources}:
        del sources[adresse]
    if en_echec:
        return abandonnes

    versions = {a.identifiant: empreinte(a.titre, a.resume) for a in collecte.articles}
    for i in traites:
        memoire[i] = {"vu": aujourd_hui.isoformat(), "empreinte": versions[i]}
        compteurs.pop(i, None)
    # Rafraîchir avant de purger : après une longue panne, un article encore dans son flux reviendrait comme nouveau.
    for table in (memoire, compteurs):
        for i, fiche in list(table.items()):
            if i in collecte.vus:
                fiche["vu"] = aujourd_hui.isoformat()
            elif (aujourd_hui - date.fromisoformat(fiche["vu"])).days > reglages.JOURS_MEMOIRE:
                del table[i]
    return abandonnes
