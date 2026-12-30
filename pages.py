"""Lecture des pages d'articles et extraction de leur texte (spec 002)."""

import http.client
import ipaddress
import logging
import re
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser
import trafilatura

import reglages
from collecte import limiter
from llm import nettoyer

# `ipaddress` les dit publiques : adresse interne d'Azure, qui héberge les machines de GitHub, et traduction d'IPv4 privées.
ADRESSES_REFUSEES = [ipaddress.ip_network(r) for r in ("168.63.129.16/32", "64:ff9b::/96")]
journal = logging.getLogger("pages")


@dataclass
class Lecture:
    texte: str
    origine: str
    cause: str
    longueur: int


# --- Téléchargement, adresses publiques seulement (FR-023) ---

def adresse_publique(ip):
    ip = ipaddress.ip_address(ip)
    ip = getattr(ip, "ipv4_mapped", None) or ip  # « ::ffff:a.b.c.d » joint l'IPv4 a.b.c.d
    return ip.is_global and not ip.is_multicast and not any(ip in reseau for reseau in ADRESSES_REFUSEES)


class ConnexionPublique:
    """Contrôle l'adresse réellement jointe, avant d'envoyer la requête : un DNS piégé ne peut pas la changer ensuite."""

    def connect(self):
        super().connect()
        ip = self.sock.getpeername()[0]
        if not adresse_publique(ip):
            self.close()
            raise OSError(f"adresse non publique, {ip}")


class ConnexionHTTP(ConnexionPublique, http.client.HTTPConnection):
    pass


class ConnexionHTTPS(ConnexionPublique, http.client.HTTPSConnection):
    pass


class HTTP(urllib.request.HTTPHandler):
    def http_open(self, requete):
        return self.do_open(ConnexionHTTP, requete)


class HTTPS(urllib.request.HTTPSHandler):
    def https_open(self, requete):
        return self.do_open(ConnexionHTTPS, requete)


# Construit à la main : `build_opener` ajouterait les proxys et les schémas file: et ftp:.
OUVREUR = urllib.request.OpenerDirector()
for gestionnaire in (HTTP(), HTTPS(), urllib.request.HTTPRedirectHandler(), urllib.request.HTTPErrorProcessor(),
                     urllib.request.HTTPDefaultErrorHandler(), urllib.request.UnknownHandler()):
    OUVREUR.add_handler(gestionnaire)


def telecharger(adresse):
    requete = urllib.request.Request(adresse, headers={
        "User-Agent": feedparser.USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.5"})
    debut, page = time.monotonic(), b""
    with OUVREUR.open(requete, timeout=reglages.DELAI_PAGE) as reponse:
        while morceau := reponse.read1(65_536):
            page += morceau
            if len(page) > reglages.PAGE_MAX:
                raise ValueError("page trop lourde")
            if time.monotonic() - debut > reglages.DELAI_PAGE:  # termine un fil déjà abandonné par `limiter`
                raise TimeoutError(f"délai dépassé ({reglages.DELAI_PAGE} s)")
    if page.startswith(b"\x1f\x8b"):
        page = zlib.decompressobj(31).decompress(page, reglages.PAGE_MAX + 1)
        if len(page) > reglages.PAGE_MAX:
            raise ValueError("page trop lourde une fois décompressée")
    return page


# --- Texte ---

def suites(texte):
    mots = re.findall(r"\w+", texte.lower())
    return {tuple(mots[i:i + 4]) for i in range(len(mots) - 3)}


def extraire(page):
    """Texte principal ; ValueError s'il est vide ou n'est sans doute pas celui de l'article (FR-021)."""
    texte = (trafilatura.extract(page, output_format="markdown", include_comments=False, include_tables=True) or "").strip()
    if not texte:
        raise ValueError("page sans texte")
    controle = trafilatura.baseline(page)[1] or ""
    a, b = suites(texte), suites(controle)
    if a and b and len(controle) > len(texte) and len(a & b) / min(len(a), len(b)) < reglages.RESSEMBLANCE_MIN:
        raise ValueError("le texte extrait n'est sans doute pas celui de l'article")
    return texte


def couper(texte):
    if len(texte) <= reglages.TEXTE_MAX:
        return texte
    texte = texte[:reglages.TEXTE_MAX]
    fin = max(texte.rfind(s) for s in (". ", ".\n", "! ", "? "))
    return texte[:fin + 1] if fin > reglages.TEXTE_MAX * 0.8 else texte


def lire_page(article, depart):
    try:
        if not article.adresse:
            raise ValueError("article sans adresse")
        if datetime.now(timezone.utc) - depart >= reglages.FIN_PAGES:
            raise TimeoutError("trop tard dans le run pour lire cette page")
        texte = limiter(lambda: extraire(telecharger(article.adresse)), reglages.DELAI_PAGE)
        if len(texte) < len(article.resume):
            raise ValueError("texte plus court que le résumé du flux")
        origine, cause = "page", ""
    except Exception as e:  # une page illisible ne doit arrêter ni l'article ni le run
        texte, origine, cause = article.resume, "flux" if article.resume else "titre", f"{type(e).__name__} : {e}"
        journal.warning("%s : page non utilisée, repli sur le %s : %s : %s", article.source,
                        "résumé" if article.resume else "titre", article.titre or article.adresse, cause)
    texte = nettoyer(texte)
    return Lecture(couper(texte), origine, cause, len(texte))


def lire_pages(articles, depart):
    with ThreadPoolExecutor(reglages.PAGES_SIMULTANEES) as fils:
        return dict(zip([a.identifiant for a in articles], fils.map(lambda a: lire_page(a, depart), articles)))
