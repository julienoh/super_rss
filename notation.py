"""Notation des articles : réponse du LLM, contrôle, points et fiche (spec 002)."""

import json
import logging
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import reglages
from collecte import Article
from llm import EchecAppel, EchecContenu, EchecService, composer, ligne
from pages import Lecture

PAYANT = ("non", "lisible", "illisible")
journal = logging.getLogger("notation")


class TechnologiesIllisibles(Exception):
    """La liste des technologies suivies est absente ou vide."""


@dataclass
class Notation:
    article: Article
    lecture: Lecture
    etat: str = "noté"
    cause: str = ""
    note: int | None = None
    note_origine: int | None = None
    calcul: str = ""
    payant: bool = False
    essentiel: str = ""
    consequence: str = ""
    faits: str = ""
    preuve: bool = False


def lire_technologies(liste):
    if not (liste or "").strip():
        raise TechnologiesIllisibles("la liste des technologies suivies est absente ou vide")
    noms = []
    for entree in liste.splitlines():
        if not entree.lstrip().startswith("#"):
            nom, _, autres = entree.partition(":")
            noms += [n.strip() for n in [nom, *autres.split(",")] if n.strip()]
    return noms


# --- Calcul de la note (FR-001, FR-040, FR-041) ---

def exclusion(reponse):
    """Motif d'exclusion, ou vide."""
    if reponse["hors_perimetre"]:
        return "hors périmètre"
    return "payant, essentiel illisible" if reponse["payant"] == "illisible" else ""


def calculer(reponse, technologies):
    """(note, détail). Le détail ne dit pas si le produit est suivi : la liste est secrète."""
    produit = reponse["produit"]
    if produit:
        if any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", produit, re.IGNORECASE) for t in technologies):
            return reglages.NOTE_PRODUIT_SUIVI, f"produit ({produit})"
        if not (reponse["sujet_ia"] or reponse["incident_france"]):
            return reglages.NOTE_PRODUIT, f"produit ({produit})"
    remplis = [(critere, points) for critere, points in reglages.POINTS.items() if reponse[critere]]
    if points := reglages.POINTS_ACTION[reponse["action"]]:
        remplis.append((f"action {reponse['action']}", points))
    total = sum(points for _, points in remplis)
    note = next((note for minimum, note in reglages.PALIERS if total >= minimum), 1)
    return note, " ".join([*(f"{critere} {points:+d}" for critere, points in remplis), f"= {total}"])


# --- Contrôle des réponses ---

def controler(texte):
    """La réponse du modèle. Un critère absent ou invalide est un échec, jamais un rejet (FR-003)."""
    try:
        reponse = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip()))
    except (ValueError, RecursionError) as e:
        raise EchecContenu(f"réponse illisible, {type(e).__name__}") from None
    if not isinstance(reponse, dict):
        raise EchecContenu("la réponse n'est pas un objet JSON")
    valides = {critere: isinstance(reponse.get(critere), bool) for critere in (*reglages.POINTS, "hors_perimetre")}
    valides |= {"action": reponse.get("action") in list(reglages.POINTS_ACTION), "payant": reponse.get("payant") in PAYANT,
                "produit": isinstance(reponse.get("produit"), str)}
    if invalides := [critere for critere, valide in valides.items() if not valide]:
        raise EchecContenu(f"critère absent ou invalide : {', '.join(invalides)}")
    reponse["produit"] = ligne(reponse["produit"])
    return reponse


def interroger(article, lecture, appels):
    consigne, contenu = composer("notation", {
        "titre": ligne(article.titre), "source": ligne(article.source), "contenu": lecture.texte})
    texte, coupee = appels.demander("notation", consigne, contenu, [article.identifiant])
    if coupee:
        raise EchecContenu("réponse coupée par la limite de taille")
    return controler(texte)


def simplifier(texte):
    texte = unicodedata.normalize("NFKC", texte).lower()
    texte = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texte)
    texte = re.sub(r"[’‘ʼ`´]", "'", texte)
    return " ".join(re.sub(r"[«»“”„\"*_#>|\\]", " ", texte).split())


def passage_trouve(passage, texte):
    passage = simplifier(passage).strip(" .…")
    return len(passage.split()) >= 5 and passage in simplifier(texte)


def remplir_fiche(notation, reponse):
    """La fiche et sa preuve ; la phrase citée n'est pas gardée (FR-038)."""
    nom = notation.article.titre or notation.article.adresse
    if invalides := [c for c in (*reglages.FICHE, "passage") if not isinstance(reponse.get(c), str)]:
        journal.warning("champ absent ou invalide, laissé vide : %s : %s", ", ".join(invalides), nom)
    fiche = {c: "" if c in invalides else ligne(reponse[c])[:limite] for c, limite in reglages.FICHE.items()}
    if "essentiel" in invalides or not any(fiche.values()):
        journal.warning("fiche absente : %s", nom)
        return
    notation.essentiel, notation.consequence, notation.faits = (fiche[c] for c in ("essentiel", "consequence", "faits"))
    if notation.essentiel:
        passage = "" if "passage" in invalides else reponse["passage"]
        notation.preuve = passage_trouve(passage, f"{notation.article.titre}\n{notation.lecture.texte}")
        if not notation.preuve:
            journal.warning("phrase de preuve introuvable, élément stratégique à vérifier : %s", nom)


# --- Notation ---

def noter_article(article, lecture, technologies, appels):
    notation = Notation(article, lecture)
    try:
        reponse = interroger(article, lecture, appels)
        notation.cause = exclusion(reponse)
        if notation.cause:
            notation.etat = "exclu"
        else:
            notation.note, notation.calcul = calculer(reponse, technologies)
            notation.payant = reponse["payant"] == "lisible"
            remplir_fiche(notation, reponse)
            if notation.note > reglages.NOTE_SANS_STRATEGIE and not notation.essentiel:
                notation.note, notation.note_origine = reglages.NOTE_SANS_STRATEGIE, notation.note
    except EchecAppel as e:
        notation.cause = str(e)
        notation.etat = ("échec de contenu" if isinstance(e, EchecContenu) else
                         "échec du service" if isinstance(e, EchecService) else "reporté")
    if notation.etat != "noté":
        journal.log(logging.INFO if notation.etat == "exclu" else logging.WARNING, "%s : article %s : %s : %s",
                    article.source, notation.etat, article.titre or article.adresse, notation.cause)
    return notation


def noter(articles, lectures, technologies, appels):
    with ThreadPoolExecutor(reglages.APPELS_SIMULTANES) as fils:
        return list(fils.map(lambda a: noter_article(a, lectures[a.identifiant], technologies, appels), articles))
