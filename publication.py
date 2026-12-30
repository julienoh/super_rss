"""Bulletin, alertes et flux RSS (spec 003). Format : contracts/flux.md."""

import logging
import os
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, time, timedelta, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

import reglages
from collecte import jour
from llm import ligne
from resultat import ACTIONS, DEGRADE, ECHEC

PARIS = ZoneInfo("Europe/Paris")
ATOM = "http://www.w3.org/2005/Atom"
# `xml.etree` les écrit sans erreur, mais un seul rend tout le flux illisible.
INTERDITS_XML = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
ET.register_namespace("atom", ATOM)
journal = logging.getLogger("publication")


# --- Textes et liens (FR-004) ---

def neutraliser(texte):
    return escape(ligne(texte))


def lien(adresse, texte):
    if adresse.lower().startswith(("http://", "https://")):
        return f'<a href="{neutraliser(adresse)}">{neutraliser(texte)}</a>'
    if adresse:
        journal.warning("adresse non web, lien inactif : %r", adresse)
    return neutraliser(texte)


def paragraphes(*parties):
    return "".join(f"<p>{partie}</p>" for partie in parties if partie)


def liens_des_journaux(adresse="", texte=""):
    tous = lien(reglages.ADRESSE_SITE, "Tous les journaux")
    return f"{lien(adresse, texte)} · {tous}" if adresse else tous


# --- Bulletin ---

def nombre(sujet):
    return len(sujet.nouveaux) + len(sujet.anciens)


def entree(sujet):
    def citer(note, adresse, source, payant):
        return f"{f'{note}/5 ' if nombre(sujet) > 1 else ''}{lien(adresse, source)}{' (payant)' if payant else ''}"

    liens = " · ".join(citer(n.note, n.article.adresse, n.article.source, n.payant) for n in sujet.nouveaux)
    if sujet.anciens:
        anciens = sorted(sujet.anciens.values(), key=lambda a: (a["paru"], a["note"]), reverse=True)
        liens += "<br>Déjà paru : " + " · ".join(
            f"{citer(a['note'], a['adresse'], a['source'], a['payant'])} ({date.fromisoformat(a['paru']):%d/%m})" for a in anciens)
    compte = f" ({nombre(sujet)}{'*' if sujet.anciens else ''})" if nombre(sujet) > 1 else ""
    return (f"<details><summary><strong>{sujet.note}/5 - {neutraliser(sujet.titre)}{compte}</strong></summary>" + paragraphes(
        neutraliser(sujet.texte),
        sujet.explicite and f"Conséquence explicite : {neutraliser(sujet.explicite)}",
        sujet.deduite and f"Conséquence déduite IA : {neutraliser(sujet.deduite)}",
        liens) + "</details>")


def pied(resultat, collecte):
    majorite = 2 * sum(bool(s.erreur) for s in collecte.sources) > len(collecte.sources)
    a_verifier = [s for s in collecte.sources if s.etat in ("défaillante", "muette") or majorite and s.erreur]
    return paragraphes(
        resultat.valeur == DEGRADE and f"Run dégradé : {neutraliser(resultat.detail)}",
        a_verifier and "Sources à vérifier :" + "".join(
            f"<br>{neutraliser(s.source.nom)} : {s.etat}{f', {neutraliser(s.erreur)}' if s.erreur else ''}" for s in a_verifier))


def composer_bulletin(sujets, resultat, collecte, maintenant, journal=None):
    """`journal` : (adresse, prix à afficher) du journal de ce run, s'il existe."""
    def ordre(s):
        jour_du_sujet = jour(max((n.article.date for n in s.nouveaux if n.article.date), default=maintenant))
        return s.strategique, jour_du_sujet, s.note, nombre(s)

    adresse, prix = journal or ("", "")
    return ("".join(map(entree, sorted(sujets, key=ordre, reverse=True))) + pied(resultat, collecte)
            + paragraphes(liens_des_journaux(adresse, f"Journal du {jour(maintenant):%d/%m/%Y} ({prix})")))


# --- Suivi des runs (data-model.md) ---

def suivre(etat, resultat, maintenant, bulletin="", lien=""):
    """`bulletin` : HTML à publier. `lien` : journal du run ou, à défaut, son exécution."""
    moment = maintenant.astimezone(timezone.utc).isoformat()
    if resultat.valeur == ECHEC:
        if "panne" not in etat:
            etat["panne"] = {"debut": moment, "cause": resultat.cause, "runs": 0}
            journal.error("début de panne : %s", resultat.cause)
        etat["panne"] |= {"derniere_cause": resultat.cause, "detail": resultat.detail, "runs": etat["panne"]["runs"] + 1, "lien": lien}
    elif panne := etat.pop("panne", None):
        duree = jour(maintenant) - jour(datetime.fromisoformat(panne["debut"]))
        journal.info("fin de panne après %d jours et %d runs en échec : %s", duree.days, panne["runs"], panne["derniere_cause"])
    if bulletin:
        etat["bulletin"] = {"date": moment, "html": bulletin}
    gardes = [r for r in etat.get("runs", [])
              if (jour(maintenant) - jour(datetime.fromisoformat(r["date"]))).days <= reglages.JOURS_RUNS]
    etat["runs"] = [*gardes, {"date": moment, "resultat": resultat.valeur}]


def journee(moment):
    # Soustraire à l'heure de Paris, et non en UTC : sinon, le changement d'heure décale la journée.
    return (moment.astimezone(PARIS) - reglages.DEBUT_JOURNEE).date()


def depart_silence(etat):
    """(journée du dernier bulletin, journée d'où part le décompte avant l'alerte) (research.md, R6)."""
    runs = [(journee(datetime.fromisoformat(r["date"])), r["resultat"]) for r in etat["runs"]]
    # shortcut: sans aucun bulletin depuis plus de 30 jours, le premier run est oublié et l'alerte change d'identifiant chaque
    # jour ; conserver la date du premier run si le cas se présente.
    dernier = (journee(datetime.fromisoformat(etat["bulletin"]["date"])) if "bulletin" in etat else runs[0][0] - timedelta(days=1))
    return dernier, max([dernier, *(j for j, valeur in runs if valeur == ECHEC)])


# --- Flux ---

def heure(moment):
    return f"{moment.astimezone(PARIS):%d/%m/%Y à %-Hh%M}"


def alerte_panne(panne):
    debut = datetime.fromisoformat(panne["debut"])
    return (f"⚠ Veille en panne depuis le {jour(debut):%d/%m} : {panne['cause']}", f"panne-{debut:%Y%m%d-%H%M}", debut, paragraphes(
        f"Début : {heure(debut)}",
        f"Cause initiale : {panne['cause']}",
        panne["derniere_cause"] != panne["cause"] and f"Dernière cause : {panne['derniere_cause']}",
        panne["detail"] and f"Détail : {neutraliser(panne['detail'])}",
        f"Runs en échec : {panne['runs']}",
        f"Action attendue : {ACTIONS[panne['derniere_cause']]}",
        liens_des_journaux(panne["lien"], "Dernier run en échec")))


def alerte_silence(etat, depart, jours):
    dernier = f"{jour(datetime.fromisoformat(etat['bulletin']['date'])):%d/%m/%Y}" if "bulletin" in etat else "aucun bulletin encore publié"
    runs = "".join(f"<br>{datetime.fromisoformat(r['date']).astimezone(PARIS):%d/%m à %-Hh%M} : {r['resultat']}"
                   for r in etat["runs"][:-reglages.RUNS_CITES - 1:-1])
    debut = datetime.combine(depart + timedelta(days=reglages.JOURS_SILENCE), time(), PARIS) + reglages.DEBUT_JOURNEE
    return (f"⚠ Aucun bulletin depuis {jours} jours", f"silence-{depart:%Y%m%d}", debut, paragraphes(
        f"Dernier bulletin : {dernier}", f"Derniers runs :{runs}", liens_des_journaux()))


def composer_elements(etat, maintenant):
    """(titre, identifiant, date, HTML) de chaque élément : l'alerte en cours, puis le dernier bulletin."""
    elements = []
    if "panne" in etat:
        elements.append(alerte_panne(etat["panne"]))
    elif etat.get("runs"):
        dernier, depart = depart_silence(etat)
        if (journee(maintenant) - depart).days >= reglages.JOURS_SILENCE:
            elements.append(alerte_silence(etat, depart, (journee(maintenant) - dernier).days))
    if "bulletin" in etat:
        paru = datetime.fromisoformat(etat["bulletin"]["date"])
        elements.append((f"Digest du {heure(paru)}", f"bulletin-{paru:%Y%m%d-%H%M}", paru, etat["bulletin"]["html"]))
    return elements


def ecrire_flux(etat, chemin, maintenant):
    def ajouter(parent, balise, texte, **attributs):
        ET.SubElement(parent, balise, attributs).text = INTERDITS_XML.sub("", texte)

    racine = ET.Element("rss", version="2.0")
    canal = ET.SubElement(racine, "channel")
    ajouter(canal, "title", "Veille IA et cybersécurité")
    ajouter(canal, "link", reglages.ADRESSE_SITE)
    ajouter(canal, "description", "Ce qui aide un décideur dans l'actualité de l'IA et de la cybersécurité, trié par un LLM")
    ajouter(canal, "language", "fr")
    ajouter(canal, "lastBuildDate", format_datetime(maintenant.astimezone(timezone.utc)))
    ET.SubElement(canal, f"{{{ATOM}}}link", href=reglages.ADRESSE_FLUX, rel="self", type="application/rss+xml")
    for titre, identifiant, moment, html in composer_elements(etat, maintenant):
        element = ET.SubElement(canal, "item")
        ajouter(element, "title", titre)
        ajouter(element, "guid", f"{reglages.ADRESSE_FLUX}#{identifiant}", isPermaLink="false")
        ajouter(element, "pubDate", format_datetime(moment.astimezone(timezone.utc)))
        ajouter(element, "description", html)
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = f"{chemin}.tmp"
    ET.ElementTree(racine).write(temporaire, encoding="utf-8", xml_declaration=True)
    os.replace(temporaire, chemin)
