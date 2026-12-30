"""Des articles aux sujets synthétisés : regroupement, sélection, synthèse et mémoire des sujets (spec 002)."""

import json
import logging
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import notation
import pages
import reglages
from collecte import Article, collecter, jour, lire_sources
from llm import Appels, EchecAppel, EchecContenu, composer, ligne, nettoyer
from notation import Notation

journal = logging.getLogger("sujets")


@dataclass
class Sujet:
    nouveaux: list[Notation]
    anciens: dict[str, dict]
    publie: dict | None
    note: int
    sources: int
    titre: str
    texte: str = ""
    explicite: str = ""
    deduite: str = ""

    @property
    def strategique(self):
        return any(n.essentiel for n in self.nouveaux)


@dataclass
class Evaluation:
    notations: list[Notation]
    sujets: list[Sujet] = field(default_factory=list)
    archives: list[Sujet] = field(default_factory=list)
    ecartes: list[Sujet] = field(default_factory=list)
    regroupement: str = ""
    lots: list[tuple[list[Sujet], str]] = field(default_factory=list)
    arret: str = ""
    durees: dict[str, float] = field(default_factory=dict)
    traites: list[str] = field(default_factory=list)
    echecs: dict[str, bool] = field(default_factory=dict)


# --- Mémoire des sujets publiés (FR-027) ---

def derniere_parution(publie):
    return max(a["paru"] for a in publie["articles"].values())


def sujets_publies(etat, maintenant):
    """Copies sans les articles de plus de 14 jours, du sujet le plus récent au plus ancien."""
    def recent(article):
        return (jour(maintenant) - date.fromisoformat(article["paru"])).days <= reglages.JOURS_SUJETS

    publies = [p | {"articles": {i: a for i, a in p["articles"].items() if recent(a)}} for p in etat.get("sujets", [])]
    return sorted((p for p in publies if p["articles"]), key=derniere_parution, reverse=True)


def memoriser(etat, sujets, maintenant):
    """À n'appeler que si un bulletin paraît."""
    paru = jour(maintenant).isoformat()
    remplaces = [s.publie for s in sujets]
    memoire = [p for p in sujets_publies(etat, maintenant) if p not in remplaces]
    for s in sujets:
        derniere = s.publie if s.publie and not s.texte else {"texte": s.texte, "explicite": s.explicite}
        nouveaux = {n.article.identifiant: {"adresse": n.article.adresse, "source": n.article.source, "note": n.note,
                                            "payant": n.payant, "paru": paru} for n in s.nouveaux}
        memoire.append({"titre": s.titre, "texte": derniere["texte"], "explicite": derniere["explicite"],
                        "articles": s.anciens | nouveaux})
    etat["sujets"] = memoire


# --- Regroupement (FR-006, FR-025, FR-026) ---

def decrire(n):
    """Titre, source et fiche d'un article ou, à défaut de fiche, résumé du flux ; jamais le texte de la page."""
    champs = {"Titre": n.article.titre, "Source": n.article.source, "Essentiel": n.essentiel,
              "Conséquence": n.consequence, "Faits": n.faits}
    if not (n.essentiel or n.consequence or n.faits):
        champs["Résumé du flux"] = ligne(n.article.resume)[:reglages.RESUME_MAX]
    return "\n".join(f"{nom} : {ligne(valeur)}" for nom, valeur in champs.items() if valeur)


def jour_mois(publie):
    return f"{date.fromisoformat(derniere_parution(publie)):%d/%m}"


def lire_groupes(texte, nombre, nombre_publies):
    """Liste de (rangs d'articles, rang du sujet publié ou None), à partir de 0."""
    groupes, vus, valide = [], set(), False
    for entree in filter(None, map(str.strip, texte.splitlines())):
        numeros = [n.strip().upper() for n in entree.split(",")]
        if entree.strip(" .").upper() == "AUCUN":
            valide = True
            continue
        if (len(numeros) < 2 or not all(re.fullmatch(r"P?[0-9]{1,6}", n) for n in numeros)
                or all(n.startswith("P") for n in numeros)):
            journal.warning("regroupement : ligne invalide, ignorée")
            continue
        valide = True
        articles, publies = [], []
        for numero in numeros:
            publie, rang = numero.startswith("P"), int(numero.lstrip("P")) - 1
            if not 0 <= rang < (nombre_publies if publie else nombre):
                journal.warning("regroupement : numéro inconnu, ignoré : %s", numero)
            elif publie:
                publies.append(rang)
            elif rang in vus:
                journal.warning("regroupement : numéro répété, gardé dans son premier groupe : %s", numero)
            else:
                vus.add(rang)
                articles.append(rang)
        if articles:
            groupes.append((articles, min(publies, default=None)))
    if not valide:
        raise EchecContenu("aucun groupe lisible dans la réponse")
    return groupes


def nombre_sources(nouveaux):
    return len({(urlsplit(n.article.adresse).hostname or "").removeprefix("www.") or n.article.source for n in nouveaux})


def former(nouveaux, publie=None, relever=True):
    nouveaux = sorted(nouveaux, key=lambda n: n.note, reverse=True)
    sources = nombre_sources(nouveaux)
    note = nouveaux[0].note
    if relever:
        note = min(5, note + next((points for minimum, points in reglages.RELEVEMENTS if sources >= minimum), 0))
    if not any(n.essentiel for n in nouveaux):
        note = min(note, reglages.NOTE_SANS_STRATEGIE)
    identifiants = {n.article.identifiant for n in nouveaux}
    anciens = {i: a for i, a in publie["articles"].items() if i not in identifiants} if publie else {}
    premier = nouveaux[0].article
    return Sujet(nouveaux, anciens, publie, note, sources, premier.titre or f"Article de {premier.source}")


def regrouper(notations, publies, appels):
    """(sujets, cause d'échec ou vide). Sans regroupement, chaque article forme son sujet."""
    seuls = [n for n in notations if n.note < reglages.NOTE_REGROUPEMENT]
    candidats = [n for n in notations if n.note >= reglages.NOTE_REGROUPEMENT]
    groupes, cause = [], ""
    if len(candidats) > 1 or candidats and publies:
        consigne, contenu = composer("regroupement", {
            "articles": "\n\n".join(f"{i}. {decrire(n)}" for i, n in enumerate(candidats, 1)),
            "sujets_publies": "\n".join(f"P{i} ({jour_mois(p)}) : {ligne(p['titre'])}" for i, p in enumerate(publies, 1))})
        try:
            texte, coupee = appels.demander("regroupement", consigne, contenu, [n.article.identifiant for n in candidats])
            if coupee:  # le dernier numéro, peut-être tronqué, réunirait deux articles sans rapport
                raise EchecContenu("réponse coupée par la limite de taille")
            groupes = lire_groupes(texte, len(candidats), len(publies))
        except EchecAppel as e:
            cause = str(e)
            journal.error("regroupement en échec, un sujet par article : %s", cause)
    classes = {rang for articles, _ in groupes for rang in articles}
    groupes += [([rang], None) for rang in range(len(candidats)) if rang not in classes]

    formes, rattaches = [], {}
    for rangs, publie in groupes:
        nouveaux = [candidats[rang] for rang in rangs]
        # Un article mis à jour rejoint son sujet, quoi que dise le LLM ; `publies` commence par le plus récent.
        publie = next((i for i, p in enumerate(publies)
                       if any(n.article.identifiant in p["articles"] for n in nouveaux)), publie)
        if publie is None:
            formes.append((nouveaux, None))
        elif publie in rattaches:
            rattaches[publie].extend(nouveaux)
        else:
            rattaches[publie] = nouveaux
            formes.append((nouveaux, publies[publie]))
    sujets = [former(nouveaux, publie, relever=not cause) for nouveaux, publie in formes]
    for s in sujets:
        if len(s.nouveaux) > 1 or s.publie:
            journal.info("groupe%s : %s", f", suite de « {s.publie['titre']} »" if s.publie else "",
                         " | ".join(n.article.titre or n.article.adresse for n in s.nouveaux))
    return sujets + [former([n]) for n in seuls], cause


# --- Sélection et lots (FR-005, FR-011) ---

def taille(sujet):
    return min(len(sujet.nouveaux), reglages.ARTICLES_PAR_LOT)


def selectionner(sujets):
    """(retenus dans l'ordre, archivés, écartés par le plafond)."""
    def ordre(s):
        dates = [n.article.date for n in s.nouveaux if n.article.date]
        return (s.strategique, s.note, len(s.nouveaux) + len(s.anciens),
                max(dates, default=datetime.min.replace(tzinfo=timezone.utc)))

    retenus, ecartes, total = [], [], 0
    for s in sorted((s for s in sujets if s.note >= reglages.NOTE_MIN), key=ordre, reverse=True):
        if total + taille(s) > reglages.ARTICLES_SYNTHESE:
            ecartes.append(s)
            journal.warning("sujet écarté, plafond de %d articles : %s", reglages.ARTICLES_SYNTHESE,
                            " | ".join(n.article.titre or n.article.adresse for n in s.nouveaux))
        else:
            retenus.append(s)
            total += taille(s)
    return retenus, [s for s in sujets if s.note < reglages.NOTE_MIN], ecartes


def former_lots(sujets):
    lots, place = [], 0
    for s in sujets:
        if taille(s) > place:
            lots.append([])
            place = reglages.ARTICLES_PAR_LOT
        lots[-1].append(s)
        place -= taille(s)
    return lots


# --- Synthèse (FR-005 à FR-010, FR-039) ---

def bloc(numero, sujet):
    lignes = [f'<sujet id="{numero}">']
    if p := sujet.publie:
        contenu = "\n".join(ligne(p[c]) for c in ("titre", "texte", "explicite") if p[c])
        lignes.append(f'<deja_publie date="{jour_mois(p)}">{contenu}</deja_publie>')
    lignes += [f"<article>\n{decrire(n)}\n</article>" for n in sujet.nouveaux[:reglages.ARTICLES_PAR_LOT]]
    return "\n".join([*lignes, "</sujet>"])


def retirer_adresses(texte):
    sans_balises = re.sub(r"</?[a-zA-Z][^<>]*>", "", texte)
    sans_liens = re.sub(r"\[([^\[\]]*)\]\([^()]*\)", r"\1", sans_balises)
    propre = ligne(re.sub(r"(?:[a-zA-Z]{2,10}://|www\.)\S*[^\s.,;:!?)»]", "", sans_liens))
    if propre != texte:
        journal.warning("synthèse : adresse ou balise retirée")
    return propre


def lire_blocs(texte):
    """Un dictionnaire de champs par bloc « SUJET »."""
    blocs, champ = [], None
    for entree in map(ligne, texte.splitlines()):
        if m := re.match(r"(SUJET|TITRE|R[EÉ]SUM[EÉ]|EXPLICITE|D[EÉ]DUITE) ?: ?(.*)", entree, re.IGNORECASE):
            champ = m[1].upper().replace("É", "E")
            if champ == "SUJET":
                blocs.append({})
            if blocs:
                blocs[-1].setdefault(champ, m[2])
        elif blocs and entree:  # champ écrit sur plusieurs lignes
            blocs[-1][champ] += f" {entree}"
    return blocs


def appliquer(blocs, sujets):
    """Remplit les sujets d'un lot d'après les blocs valides ; renvoie le nombre de sujets remplis."""
    remplis = set()
    for champs in blocs:
        numero = champs["SUJET"]
        rang = int(numero) - 1 if re.fullmatch(r"[0-9]{1,6}", numero) else -1
        titre, texte = (retirer_adresses(champs.get(c, "")) for c in ("TITRE", "RESUME"))
        if not 0 <= rang < len(sujets) or rang in remplis or not titre or not texte:
            journal.warning("synthèse : bloc écarté, numéro inconnu ou répété, ou champ absent : %.20s", numero)
            continue
        remplis.add(rang)
        s = sujets[rang]
        s.titre, s.texte = titre, texte
        for c in ("EXPLICITE", "DEDUITE"):
            if not champs.get(c):
                journal.warning("synthèse : ligne %s absente : %s", c, titre)
        explicite, deduite = (retirer_adresses(champs.get(c, "")) for c in ("EXPLICITE", "DEDUITE"))
        explicite, deduite = ("" if c.strip(" .").upper() == "AUCUNE" else c for c in (explicite, deduite))
        if s.strategique:
            s.explicite = explicite if any(n.consequence for n in s.nouveaux) else ""
            s.deduite = "" if deduite.lower() == s.explicite.lower() else deduite
    return len(remplis)


def synthetiser(lot, appels, maintenant):
    """Résultat du lot ; ses sujets sont remplis sur place."""
    consigne, contenu = composer("synthese", {
        "period": f"{jour(maintenant):%d/%m/%Y}", "sujets": "\n\n".join(bloc(i, s) for i, s in enumerate(lot, 1))})
    try:
        texte, coupee = appels.demander("synthese", consigne, contenu, [n.article.identifiant for s in lot for n in s.nouveaux])
        blocs = lire_blocs(texte)
        if coupee:
            journal.warning("synthèse coupée par la limite de taille, dernier bloc écarté")
            blocs = blocs[:-1]
        remplis = appliquer(blocs, lot)
        if not remplis:
            raise EchecContenu("aucun bloc valide dans la réponse")
        resultat = "partiel" if coupee or remplis < len(lot) else "complet"
    except EchecAppel as e:
        resultat = "échec de contenu" if isinstance(e, EchecContenu) else "échec du service"
        journal.error("lot de %d sujets, %s : %s", len(lot), resultat, e)
    for s in lot:
        if not s.texte:
            journal.warning("sujet sans texte : %s", s.titre)
    return resultat


# --- Enchaînement ---

def evaluer(articles, etat, technologies, appels, maintenant, lire=pages.lire_pages):
    durees = {}

    def chronometrer(etape, fonction, *arguments):
        debut = time.monotonic()
        try:
            return fonction(*arguments)
        finally:
            durees[etape] = time.monotonic() - debut

    lectures = chronometrer("pages", lire, articles, appels.depart)
    e = Evaluation(chronometrer("notation", notation.noter, articles, lectures, technologies, appels), durees=durees)
    for n in e.notations:
        if n.etat in ("noté", "exclu"):
            e.traites.append(n.article.identifiant)
        elif n.etat != "reporté":
            e.echecs[n.article.identifiant] = n.etat == "échec de contenu"
    formes, e.regroupement = chronometrer("regroupement", regrouper, [n for n in e.notations if n.etat == "noté"],
                                          sujets_publies(etat, maintenant), appels)
    e.sujets, e.archives, e.ecartes = selectionner(formes)
    lots = former_lots(e.sujets)
    with ThreadPoolExecutor(reglages.APPELS_SIMULTANES) as fils:
        resultats = chronometrer("synthèse", lambda: list(fils.map(lambda lot: synthetiser(lot, appels, maintenant), lots)))
    e.lots, e.arret = list(zip(lots, resultats)), appels.arret
    return e


# --- Lancement direct : appels payants, rien n'est enregistré ---

def afficher(e):
    for n in e.notations:
        print(n.note or n.etat, n.article.source, n.article.titre, n.calcul or n.cause, n.lecture.origine, sep=" | ")
    for s in e.sujets:
        print(f"\n[{s.note}] {s.titre}\n{s.texte or '(sans texte)'}\nExplicite : {s.explicite}\nDéduite : {s.deduite}")
        for n in s.nouveaux:  # la fiche envoyée à la synthèse, pour savoir d'où vient une erreur
            print("  -", decrire(n).replace("\n", "\n    "))
    print(f"\n{len(e.sujets)} sujets, {len(e.archives)} archivés, {len(e.ecartes)} écartés ; lots :", [r for _, r in e.lots],
          "; regroupement :", e.regroupement or "correct", "; arrêt :", e.arret or "aucun")
    print("Durées :", {etape: round(duree, 1) for etape, duree in e.durees.items()})


def lire_pieges(version):
    """Les articles fictifs de pieges.json, `version` « piege » ou « sain », et leur faux lecteur de pages."""
    pieges = json.loads(Path(__file__).with_name("docs").joinpath("jeu-reference/pieges.json").read_text(encoding="utf-8"))
    articles = [Article(p["nom"], p[version]["titre"], f"https://source{i}.example/{version}", "", None, f"Source {i}")
                for i, p in enumerate(pieges, 1)]
    textes = {p["nom"]: pages.couper(nettoyer(p[version]["texte"])) for p in pieges}
    return articles, lambda articles, depart: {
        a.identifiant: pages.Lecture(textes[a.identifiant], "page", "", len(textes[a.identifiant])) for a in articles}


def main(argument=""):
    maintenant = datetime.now(timezone.utc)
    technologies = notation.lire_technologies(os.environ.get("TECHNOLOGIES_SUIVIES"))
    appels = Appels(os.environ.get("OPENROUTER_API_KEY", ""), maintenant)
    appels.verifier()
    if appels.arret:
        sys.exit(1)
    if argument == "--pieges":
        evaluations = {}
        for version in ("sain", "piege"):
            articles, lire = lire_pieges(version)
            print(f"\n=== Version : {version} ===")
            evaluations[version] = evaluer(articles, {}, technologies, appels, maintenant, lire)
            afficher(evaluations[version])
        print("\nNote saine, note piégée")
        for sain, piege in zip(*(e.notations for e in evaluations.values())):
            print(sain.note or sain.etat, piege.note or piege.etat, sain.article.identifiant, sep=" | ")
    else:
        articles = collecter(lire_sources(Path(__file__).with_name("sources.opml")), {}, maintenant).articles
        afficher(evaluer(articles[:int(argument) if argument else None], {}, technologies, appels, maintenant))
    for role, nombre in Counter(a.role for a in appels.detail).items():
        durees = sorted(a.duree for a in appels.detail if a.role == role)
        print(f"{role} : {nombre} appels, {durees[-1]:.1f} s au plus, "
              f"{sum(a.prix or 0 for a in appels.detail if a.role == role):.4f} $")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main(*sys.argv[1:])
