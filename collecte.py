"""Collecte des sources : lecture des flux, choix des articles et état des sources (spec 001)."""

import gzip
import hashlib
import html
import io
import logging
import re
import threading
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import feedparser

import reglages

journal = logging.getLogger("collecte")


class SourcesIllisibles(Exception):
    """Le fichier de sources est absent, invalide ou sans aucune source valide."""


@dataclass
class Source:
    nom: str
    adresse: str
    defaut: str = ""


@dataclass
class Article:
    identifiant: str
    titre: str
    adresse: str
    resume: str
    date: datetime | None
    source: str


@dataclass
class EtatSource:
    source: Source
    etat: str
    erreur: str
    recuperes: int
    dernier_article: datetime | None


@dataclass
class Collecte:
    articles: list[Article]
    reportes: list[tuple[Article, str]]
    vus: set[str]
    sources: list[EtatSource]
    comptes: Counter


def lire_sources(chemin):
    try:
        elements = ET.parse(chemin).iter("outline")
    except (OSError, ET.ParseError, LookupError, ValueError) as e:  # les deux dernières : encodage
        # Ce message paraît dans le flux public : ni dossier, ni texte d'OSError, qui cite le chemin.
        raise SourcesIllisibles(f"{Path(chemin).name} : {getattr(e, 'strerror', None) or e}") from e
    sources, noms, adresses = [], set(), set()
    for element in elements:
        adresse = element.get("xmlUrl")
        if adresse is None:
            continue
        nom = " ".join((element.get("title") or element.get("text") or "").split())
        defaut = ("source sans nom" if not nom else "nom déjà utilisé par une autre source" if nom in noms
                  else "adresse déjà utilisée par une autre source" if adresse in adresses else "")
        sources.append(Source(nom or adresse, adresse, defaut))
        noms.add(nom)
        adresses.add(adresse)
    if all(s.defaut for s in sources):
        raise SourcesIllisibles(f"{Path(chemin).name} : aucune source valide")
    return sources


def limiter(fonction, delai):
    """Résultat de `fonction`, ou TimeoutError : le délai d'urllib vaut par opération réseau, pas pour l'ensemble."""
    futur = Future()

    def lancer():
        try:
            futur.set_result(fonction())
        except BaseException as e:
            futur.set_exception(e)

    threading.Thread(target=lancer, daemon=True).start()
    try:
        return futur.result(delai)
    except TimeoutError:
        if futur.done():
            raise
        raise TimeoutError(f"délai dépassé ({delai} s)") from None


def telecharger(adresse, delai):
    def lire():
        requete = urllib.request.Request(adresse, headers={
            "User-Agent": feedparser.USER_AGENT, "Accept": feedparser.http.ACCEPT_HEADER})
        # Ce délai vaut par opération réseau : il ne sert qu'à terminer un fil déjà abandonné.
        with urllib.request.urlopen(requete, timeout=2 * delai) as reponse:
            contenu = reponse.read()
        # deepmind.google envoie du gzip sans qu'on le demande
        return gzip.decompress(contenu) if contenu.startswith(b"\x1f\x8b") else contenu

    try:
        contenu = limiter(lire, delai)
    except TimeoutError as e:
        return b"", str(e)
    except Exception as e:
        return b"", f"{type(e).__name__} : {e}"
    return contenu, "" if contenu else "réponse vide"


def jour(moment):
    return moment.astimezone(ZoneInfo("Europe/Paris")).date()


def identifier(adresse, titre):
    if not adresse:
        return f"titre:{titre}"
    partie = urlsplit(adresse)
    parametres = "&".join(p for p in partie.query.split("&")
                          if not re.fullmatch(reglages.PARAMETRES_SUIVI, p.split("=")[0], re.IGNORECASE))
    return urlunsplit(("https", partie.netloc.lower(), partie.path, parametres, ""))


def empreinte(titre, resume):
    """Sans les espaces : une balise ajoutée ou retirée peut en déplacer."""
    return hashlib.sha256("".join(f"{titre}|{resume}".split()).encode()).hexdigest()[:12]


def texte(contenu):
    """Sans balises, espaces réduits."""
    # « [^<>] » et « \Z » gardent un temps proportionnel à la taille, même si un flux ne ferme pas ses balises.
    sans_balises = re.sub(r"</?[a-zA-Z][^<>]*>|<!--.*?(?:-->|\Z)", " ", contenu, flags=re.DOTALL)
    return " ".join(html.unescape(sans_balises).split())


def lire_adresse(entree, source):
    lien = entree.get("link", "")
    try:
        partie = urlsplit(lien)
        if not lien or partie.scheme in ("http", "https") and partie.netloc:
            return lien
        cause = "ce n'est pas une adresse web"
    except ValueError as e:
        cause = e
    journal.warning("%s : adresse d'article invalide, ignorée : %r (%s)", source.nom, lien, cause)
    return ""


def lire_date(entree, source):
    for champ in ("published", "updated"):
        # Sans ce test, feedparser donne « published » quand « updated » manque.
        if champ not in entree or not entree[champ]:
            continue
        try:
            return datetime(*entree[f"{champ}_parsed"][:6], tzinfo=timezone.utc)
        except (TypeError, ValueError):  # TypeError : feedparser rend None pour une date qu'il ne comprend pas
            journal.warning("%s : date d'article invalide, ignorée : %r", source.nom, entree[champ])
    return None


def lire_articles(contenu, source, maintenant):
    # BytesIO : feedparser prendrait un contenu brut pour un nom de fichier à ouvrir.
    flux = feedparser.parse(io.BytesIO(contenu))
    if not flux.entries and (flux.bozo or not flux.get("version")):
        raise ValueError(f"flux illisible, {flux.get('bozo_exception', 'format inconnu')}")
    articles = []
    for entree in flux.entries:
        titre, adresse, date = texte(entree.get("title", "")), lire_adresse(entree, source), lire_date(entree, source)
        if not titre and not adresse:
            journal.warning("%s : article écarté, sans adresse ni titre", source.nom)
            continue
        if date and date > maintenant:
            date = None
        articles.append(Article(identifier(adresse, titre), titre, adresse, texte(entree.get("summary", "")), date, source.nom))
    return articles


def dernier_article(lus, erreur, conservee, connus, maintenant):
    dates = [a.date for a in lus if a.date]
    if not dates and any(a.identifiant not in connus for a in lus):
        dates = [maintenant]
    if conservee:
        dates.append(datetime.fromisoformat(conservee))
    if not dates and not erreur:
        dates = [maintenant]
    return max(dates, default=None)


def etat_source(source, erreur, lecture, dernier, maintenant):
    def jours(moment):
        return (jour(maintenant) - jour(moment)).days

    if not erreur:
        return "muette" if jours(dernier) > reglages.JOURS_MUETTE else "correcte"
    if source.defaut or not lecture or jours(lecture) >= reglages.JOURS_DEFAILLANTE:
        return "défaillante"
    return "en erreur"


def choisir(entrees, traites, echecs):
    """Étapes 1 à 4 de « Sélection des articles » (data-model.md). `entrees` : (article, début de la fenêtre, bilan)."""
    versions = defaultdict(set)
    for article, _, _ in entrees:
        versions[article.identifiant].add(empreinte(article.titre, article.resume))
    mis_a_jour = {i for i in versions if i in traites and traites[i]["empreinte"] not in versions[i]}

    def nombre_echecs(article):
        return echecs.get(article.identifiant, {}).get("nombre", 0)

    comptes, premiers = Counter(), {}
    for article, debut, bilan in entrees:
        repris = article.identifiant in mis_a_jour or 0 < nombre_echecs(article) < reglages.ECHECS_ABANDON
        if article.date and article.date < debut and not repris:
            continue
        comptes["récupérés"] += 1
        bilan.recuperes += 1
        if article.identifiant in premiers:
            comptes["doublons"] += 1
        else:
            premiers[article.identifiant] = article

    choisis = []
    for identifiant, article in premiers.items():
        if nombre_echecs(article) >= reglages.ECHECS_ABANDON:
            comptes["abandonnés"] += 1
            continue
        if identifiant in mis_a_jour:
            comptes["mis à jour"] += 1
            article.date = None
        elif identifiant in traites:
            comptes["déjà traités"] += 1
            continue
        choisis.append(article)
    # Le tri est stable : à date égale, l'ordre du fichier de sources puis du flux est conservé.
    choisis.sort(key=lambda a: a.date or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return choisis, comptes


def plafonner(choisis):
    articles, reportes, par_source = [], [], Counter()
    for article in choisis:
        par_source[article.source] += 1
        if par_source[article.source] > reglages.ARTICLES_PAR_SOURCE:
            motif = "plafond par source"
        elif len(articles) == reglages.ARTICLES_PAR_RUN:
            motif = "plafond du run"
        else:
            articles.append(article)
            continue
        reportes.append((article, motif))
        journal.warning("%s : article reporté, %s : %s", article.source, motif, article.titre or article.adresse)
    return articles, reportes


def collecter(sources, etat, maintenant, telecharger=telecharger):
    suivi, traites, echecs = (etat.get(cle, {}) for cle in ("sources", "traites", "echecs"))
    with ThreadPoolExecutor(reglages.LECTURES_SIMULTANEES) as fils:
        reponses = list(fils.map(
            lambda s: (b"", s.defaut) if s.defaut else telecharger(s.adresse, reglages.DELAI_SOURCE), sources))

    entrees, bilans = [], []
    for source, (contenu, erreur) in zip(sources, reponses):
        lus, fiche = [], suivi.get(source.adresse, {})
        if not erreur:
            try:
                lus = lire_articles(contenu, source, maintenant)
            except Exception as e:  # un seul flux ne doit pas arrêter le run
                erreur = f"{type(e).__name__} : {e}"
        if erreur:
            journal.error("%s : %s", source.nom, erreur)
        lecture = datetime.fromisoformat(fiche["derniere_lecture"]) if "derniere_lecture" in fiche else None
        dernier = dernier_article(lus, erreur, fiche.get("dernier_article"), traites.keys() | echecs.keys(), maintenant)
        bilan = EtatSource(source, etat_source(source, erreur, lecture, dernier, maintenant), erreur, 0, dernier)
        bilans.append(bilan)
        entrees += [(article, (lecture or maintenant) - reglages.FENETRE, bilan) for article in lus]

    choisis, comptes = choisir(entrees, traites, echecs)
    articles, reportes = plafonner(choisis)
    return Collecte(articles, reportes, {article.identifiant for article, _, _ in entrees}, bilans, comptes)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    resultat = collecter(lire_sources(Path(__file__).with_name("sources.opml")), {}, datetime.now(timezone.utc))
    for a in resultat.articles:
        print(f"{a.date:%Y-%m-%d %H:%M}" if a.date else "sans date", a.source, a.titre, sep=" | ")
    for s in resultat.sources:
        print(s.source.nom, s.etat, f"{s.recuperes} récupérés", s.erreur, sep=" | ")
    print(f"{len(resultat.articles)} transmis, {len(resultat.reportes)} reportés,", dict(resultat.comptes))
