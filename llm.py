"""Appels au LLM : seul module qui connaît OpenRouter (spec 002)."""

import json
import logging
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path

import reglages
from collecte import limiter

ADRESSE = "https://openrouter.ai/api/v1"
PROMPTS = Path(__file__).with_name("prompts")
journal = logging.getLogger("llm")


class EchecAppel(Exception):
    """Un appel sans réponse utilisable ; la cause est le message."""


class EchecContenu(EchecAppel):
    """Réponse vide, illisible ou incomplète, contenu ou demande refusés : propre à l'article."""


class EchecService(EchecAppel):
    """Délai, réseau, limite de débit, indisponibilité."""

    def __init__(self, cause, attente=0):
        super().__init__(cause)
        self.attente = attente


class HorsDelai(EchecAppel):
    """Trop tard dans le run pour commencer cet appel."""


class AppelsArretes(EchecAppel):
    """Une erreur ou le plafond de dépense condamne les appels suivants."""


@dataclass
class Appel:
    role: str
    objet: list[str]
    modele: str
    fournisseur: str = ""
    duree: float = 0
    envoyes: int = 0
    cache: int = 0
    recus: int = 0
    raisonnement: int = 0
    prix: float | None = None
    erreur: str = ""
    coupee: bool = False


# --- Contenu des demandes ---

def nettoyer(texte):
    """Retire les caractères invisibles et neutralise les balises de nos consignes."""
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    texte = "".join(c for c in texte if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf", "Cs"))
    # Sélecteurs de variante et caractères sans dessin, qu'Unicode range parmi les lettres et les accents.
    texte = re.sub("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]", "", texte)
    return re.sub(r"<(?=\s*/?\s*(?:article|sujet|deja_publie))", "‹", texte, flags=re.IGNORECASE)


def ligne(texte):
    """Sur une seule ligne : un saut de ligne pourrait imiter un champ de la demande."""
    return " ".join(nettoyer(texte).split())


def composer(role, valeurs):
    """Les deux messages d'une demande. Les valeurs doivent déjà être nettoyées : elles contiennent nos balises."""
    fixe, propre = (PROMPTS / f"{role}.txt").read_text(encoding="utf-8").split("\n---\n", 1)
    return fixe.strip(), re.sub(r"\{(\w+)\}", lambda m: valeurs.get(m[1], m[0]), propre).strip()


# --- Appels ---

def classer(code, metadonnees):
    if code == 402 and metadonnees.get("limit_source") == "openrouter_in_flight_budget":
        return "passagère"
    if code == 403 and (metadonnees.get("error_type") in ("content_policy_violation", "refusal")
                        or "patterns" in metadonnees):
        return "contenu"
    if code in (401, 402, 403, 404):
        return "fatale"
    return "passagère" if code in (408, 409, 429) or code >= 500 else "contenu"


def secondes(valeur):
    try:
        return float(valeur)
    except (TypeError, ValueError):  # absent, ou une date
        return 0


class Appels:
    """Les appels d'un run et leurs plafonds, communs à tous les fils."""

    def __init__(self, cle, depart, roles=None):
        # Un saut de ligne dans la clé ferait échouer urllib, avec un message qui la cite.
        self.cle, self.depart, self.roles = "".join(cle.split()), depart, roles or reglages.ROLES
        self.arret, self.depense, self.detail = "", 0, []
        self.tentatives = reglages.TENTATIVES_RUN
        self.parametres = {}  # paramètres acceptés par le modèle de chaque rôle ; vide si la vérification a échoué
        self.verrou, self.arrete = threading.Lock(), threading.Event()

    def arreter(self, cause):
        if not self.arret:
            self.arret = cause
            journal.error("appels arrêtés : %s", cause)
        self.arrete.set()

    def requete(self, chemin, corps=None):
        """(code, contenu, secondes d'attente demandées). Une erreur dans une réponse 200 donne son propre code."""
        requete = urllib.request.Request(ADRESSE + chemin, data=json.dumps(corps).encode() if corps else None, headers={
            "Authorization": f"Bearer {self.cle}", "Content-Type": "application/json"})

        def lire():
            try:
                with urllib.request.urlopen(requete, timeout=reglages.DELAI_APPEL) as reponse:
                    return 200, reponse.read(), None
            except urllib.error.HTTPError as e:
                return e.code, e.read(), e.headers.get("Retry-After")

        code, brut, attente = limiter(lire, reglages.DELAI_APPEL)
        try:
            contenu = json.loads(brut)
        except ValueError:
            if code == 200:
                raise
            contenu = {}
        contenu = contenu if isinstance(contenu, dict) else {}
        if contenu.get("error") and not isinstance(contenu["error"], dict):
            contenu["error"] = {"message": contenu["error"]}
        if code == 200 and contenu.get("error"):
            code = contenu["error"].get("code")
            code = code if isinstance(code, int) else 500
        return code, contenu, secondes(attente)

    def masquer(self, texte):
        """Le service, ou une erreur de Python, peut citer la clé."""
        return (texte.replace(self.cle, "[clé]") if self.cle else texte)[:200]

    def message(self, code, contenu):
        return self.masquer(f"{code} {ligne(str((contenu.get('error') or {}).get('message') or 'erreur sans message'))}")

    def verifier(self):
        """Contrôle sans frais la clé, les modèles et leur raisonnement (FR-035)."""
        try:
            code, contenu, _ = self.requete("/key")
            if code == 200:
                code, contenu, _ = self.requete("/models")
            if code in (401, 402, 403):
                return self.arreter(self.message(code, contenu))
            if code != 200:
                raise ValueError(self.message(code, contenu))
            modeles = {m["id"]: m for m in contenu["data"]}
            for role, config in self.roles.items():
                modele = modeles.get(config["modele"])
                if not modele:
                    return self.arreter(f"{role} : modèle inconnu ou interdit à cette clé, {config['modele']}")
                acceptes = set(modele.get("supported_parameters") or [])
                niveaux = (modele.get("reasoning") or {}).get("supported_efforts")
                niveau = config["raisonnement"]
                if niveau and ("reasoning" not in acceptes or niveaux and niveau not in niveaux):
                    return self.arreter(f"{role} : raisonnement « {niveau} » refusé par {config['modele']}")
                self.parametres[role] = acceptes
        except (OSError, HTTPException, ValueError, KeyError, TypeError) as e:
            journal.warning("clé et modèles non vérifiés, le run continue : %s : %s", type(e).__name__, self.masquer(str(e)))

    def corps(self, role, consigne, contenu):
        config, acceptes = self.roles[role], self.parametres.get(role, ())
        corps = {"model": config["modele"], "max_tokens": config["reponse"] + config["budget_raisonnement"],
                 "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": contenu}],
                 "provider": {"require_parameters": True}}
        if config["raisonnement"]:
            corps["reasoning"] = {"effort": config["raisonnement"]}
        if config.get("fournisseur"):
            corps["provider"] |= {"order": [config["fournisseur"]], "allow_fallbacks": False}
        if "temperature" in acceptes:
            corps["temperature"] = 0
        if role == "notation" and "response_format" in acceptes:
            corps["response_format"] = {"type": "json_object"}
        return corps

    def autoriser(self, role):
        ecoule = datetime.now(timezone.utc) - self.depart
        with self.verrou:
            if self.arret:
                raise AppelsArretes(self.arret)
            if ecoule >= (reglages.FIN_NOTATION if role == "notation" else reglages.FIN_APPELS):
                raise HorsDelai(f"plus de temps, {ecoule.total_seconds() // 60:.0f} minutes après le début du run")
            if self.depense >= reglages.DEPENSE_MAX:
                self.arreter("plafond de dépense atteint")
                raise AppelsArretes(self.arret)

    def envoyer(self, corps, appel):
        try:
            code, contenu, attente = self.requete("/chat/completions", corps)
            usage = contenu.get("usage") or {}
            appel.prix = usage.get("cost")
            appel.envoyes, appel.recus = usage.get("prompt_tokens") or 0, usage.get("completion_tokens") or 0
            appel.cache = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
            appel.raisonnement = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
            appel.modele = contenu.get("model") or appel.modele
            appel.fournisseur = contenu.get("provider") or ""
            if code != 200:
                nature = classer(code, (contenu.get("error") or {}).get("metadata") or {})
                cause = self.message(code, contenu)
                if nature == "passagère":
                    raise EchecService(cause, attente)
                if nature == "contenu":
                    raise EchecContenu(cause)
                with self.verrou:
                    self.arreter(cause)
                raise AppelsArretes(cause)
            choix = contenu["choices"][0]
            fin, texte = choix.get("finish_reason"), (choix["message"].get("content") or "").strip()
            appel.coupee = fin == "length"
        except (OSError, HTTPException, ValueError, LookupError, TypeError, AttributeError) as e:
            raise EchecService(self.masquer(f"{type(e).__name__} : {e}")) from None
        if fin == "error":
            raise EchecService("génération interrompue par une erreur")
        if fin == "content_filter":
            raise EchecContenu("contenu refusé par la modération")
        if not texte:
            raise EchecContenu("réponse vide" + (", coupée par la limite de taille" if fin == "length" else ""))
        return texte, appel.coupee

    def demander(self, role, consigne, contenu, objet):
        """(texte, coupée ou non), après de nouvelles tentatives si l'erreur est passagère (FR-014)."""
        corps = self.corps(role, consigne, contenu)
        for essai in range(reglages.TENTATIVES_APPEL + 1):
            self.autoriser(role)
            appel, debut = Appel(role, objet, corps["model"]), time.monotonic()
            try:
                return self.envoyer(corps, appel)
            except (EchecContenu, EchecService, AppelsArretes) as e:
                appel.erreur, echec = str(e), e
            finally:
                appel.duree = time.monotonic() - debut
                with self.verrou:
                    self.detail.append(appel)
                    self.depense += appel.prix or 0
            if not isinstance(echec, EchecService) or essai == reglages.TENTATIVES_APPEL:
                raise echec
            attente = max(reglages.ATTENTES[essai], echec.attente)
            with self.verrou:
                if attente > reglages.ATTENTE_MAX or not self.tentatives:
                    raise echec
                self.tentatives -= 1
            cible = objet[0] if len(objet) == 1 else f"{len(objet)} articles"
            journal.warning("%s, %s : nouvelle tentative dans %g s : %s", role, cible, attente, echec)
            self.arrete.wait(attente)
