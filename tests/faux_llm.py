"""Faux OpenRouter local, et fabriques communes aux tests des specs 002 et 003."""

import json
import logging
import re
import threading
import unittest
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import llm
import reglages
from collecte import Article
from flux import MAINTENANT, il_y_a
from notation import Notation
from pages import Lecture

CLE = "sk-or-secrete"
ROLES = {role: {"modele": f"modele/{role}", "raisonnement": "low", "reponse": 100, "budget_raisonnement": 50}
         for role in ("notation", "regroupement", "synthese")}
for nom in ("pages", "llm", "notation", "sujets", "publication"):  # évite d'afficher les avertissements attendus
    logging.getLogger(nom).addHandler(logging.NullHandler())


@dataclass
class Reponse:
    texte: str = ""
    fin: str = "stop"
    prix: float | None = 0.001
    code: int = 200
    erreur: dict | str | None = None
    entetes: dict = field(default_factory=dict)
    goutte: bool = False


def erreur(code, message="refus", dans_200=False, entetes=None, **metadata):
    contenu = {"code": code, "message": message, "metadata": metadata}
    return Reponse(code=200 if dans_200 else code, erreur=contenu, entetes=entetes or {})


def fiche(**champs):
    """Réponse de notation valide ; par défaut 4 points, donc la note 4, avec un élément stratégique."""
    return json.dumps({
        "essentiel": "Un fait stratégique.", "passage": "", "consequence": "", "faits": "Des faits.",
        "hors_perimetre": False, "payant": "non", "produit": "", "sujet_ia": True, "incident_france": False,
        "obligation": False, "mouvement": True, "risque": False, "action": "aucune", "chiffre": False,
        "effet_limite": False, "promotion": False} | champs, ensure_ascii=False)


def synthese(contenu, explicite="AUCUNE", deduite="Une déduction."):
    """Un bloc valide par sujet demandé."""
    return "\n\n".join(f"SUJET : {n}\nTITRE : Titre {n}\nRESUME : Texte {n}.\nEXPLICITE : {explicite}\nDEDUITE : {deduite}"
                       for n in re.findall(r'<sujet id="(\d+)">', contenu))


def article(n, titre="", source="", **champs):
    defauts = {"identifiant": f"https://site{n}.org/a", "adresse": f"https://site{n}.org/a", "resume": f"Résumé {n}",
               "date": il_y_a(hours=1)}
    return Article(titre=titre or f"Article {n}.", source=source or f"Source {n}", **(defauts | champs))


def noter(n, note=4, essentiel="Essentiel", consequence="", faits="Faits", **champs):
    return Notation(article(n, **champs), Lecture("PAGE", "page", "", 4), note=note, essentiel=essentiel,
                    consequence=consequence, faits=faits)


def publie(titre="Ancien titre", jours=6, articles=(90, 91), **champs):
    paru = (MAINTENANT - timedelta(days=jours)).date().isoformat()
    return {"titre": titre, "texte": "Ancien texte.", "explicite": "Ancienne conséquence.", "articles": {
        f"https://site{n}.org/a": {"adresse": f"https://site{n}.org/a", "source": f"Source {n}", "note": 4, "payant": False,
                                   "paru": paru} for n in articles}} | champs


def lire(articles, depart):
    return {a.identifiant: Lecture(f"PAGE de {a.titre}", "page", "", 10) for a in articles}


class AvecLLM(unittest.TestCase):
    """`regles` : rôle → texte, Reponse, ou fonction du contenu envoyé. `demandes` : corps reçus, dans l'ordre."""

    def setUp(self):
        self.regles = {"notation": fiche(), "regroupement": "AUCUN", "synthese": synthese}
        self.demandes, self.acces, self.verrou = [], {}, threading.Lock()
        self.modeles = [{"id": config["modele"], "supported_parameters": ["reasoning", "temperature", "response_format"],
                         "reasoning": {"supported_efforts": ["low", "high"]}} for config in ROLES.values()]
        test, fin = self, threading.Event()

        class Serveur(BaseHTTPRequestHandler):
            def envoyer(self, code, contenu, entetes=(), goutte=False):
                self.send_response(code)
                for nom, valeur in dict(entetes).items():
                    self.send_header(nom, valeur)
                self.end_headers()
                while goutte and not fin.wait(0.02):
                    self.wfile.write(b" ")
                self.wfile.write(contenu if isinstance(contenu, bytes) else json.dumps(contenu).encode())

            def do_GET(self):
                defaut = {"/key": (200, {"data": {}}), "/models": (200, {"data": test.modeles})}[self.path]
                self.envoyer(*test.acces.get(self.path, defaut))

            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with test.verrou:
                    test.demandes.append(corps)
                regle = test.regles[corps["model"].removeprefix("modele/")]
                r = regle(corps["messages"][1]["content"]) if callable(regle) else regle
                r = Reponse(r) if isinstance(r, str) else r
                usage = {"prompt_tokens": 10, "completion_tokens": 5, "prompt_tokens_details": {"cached_tokens": 3},
                         "completion_tokens_details": {"reasoning_tokens": 2}} | ({} if r.prix is None else {"cost": r.prix})
                contenu = {"error": r.erreur} if r.erreur else {
                    "model": corps["model"], "provider": "Faux", "usage": usage,
                    "choices": [{"finish_reason": r.fin, "message": {"content": r.texte}}]}
                self.envoyer(r.code, contenu, r.entetes, r.goutte)

            def log_message(self, *args):
                pass

        class Ecoute(ThreadingHTTPServer):
            request_queue_size = 100

            def handle_error(self, *args):  # le client abandonne exprès certaines réponses
                pass

        serveur = Ecoute(("127.0.0.1", 0), Serveur)
        threading.Thread(target=serveur.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        self.addCleanup(fin.set)
        self.regler(llm, "ADRESSE", f"http://127.0.0.1:{serveur.server_port}")
        self.regler(reglages, "ATTENTES", (0, 0))

    def regler(self, module, nom, valeur):
        remplacement = mock.patch.object(module, nom, valeur)
        remplacement.start()
        self.addCleanup(remplacement.stop)

    def appels(self, minutes=0, roles=ROLES):
        """Les appels d'un run commencé il y a `minutes`."""
        return llm.Appels(CLE, datetime.now(timezone.utc) - timedelta(minutes=minutes), roles)

    def recues(self):
        return Counter(d["model"].removeprefix("modele/") for d in self.demandes)

    def contenus(self, role):
        return [d["messages"][1]["content"] for d in self.demandes if d["model"] == f"modele/{role}"]
