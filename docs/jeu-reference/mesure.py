# /// script
# requires-python = ">=3.12"
# dependencies = ["trafilatura==2.4.0", "feedparser>=6"]
# ///
"""Mesure l'accord d'un modèle de notation avec les notes du propriétaire (spec 002, SC-008).

Usage :
  uv run docs/jeu-reference/mesure.py --verifier           calcul des points seul, sans réseau
  uv run docs/jeu-reference/mesure.py --pages --cache DIR  lit les pages, sans appel payant
  uv run docs/jeu-reference/mesure.py --cache DIR          mesure complète, 132 appels

Les technologies suivies sont lues dans TECHNOLOGIES_SUIVIES, au format du secret GitHub (spec 002, FR-041) : une par ligne,
« Nom : autre nom, autre nom », « # » pour un commentaire. Pour les lire dans un fichier, à placer hors du dépôt :
  TECHNOLOGIES_SUIVIES="$(cat FICHIER)" uv run docs/jeu-reference/mesure.py --verifier

La clé est lue dans OPENROUTER_API_KEY ou, à défaut, demandée au lancement. Le texte des articles n'est gardé que dans --cache, à placer hors du dépôt.
"""

import argparse
import csv
import getpass
import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

JEU = Path(__file__).resolve().parent
RACINE = JEU.parent.parent
API = "https://openrouter.ai/api/v1"
MODELE = "deepseek/deepseek-v4.1-flash-1214"
TEXTE_MAX, NOTE_MIN, SEUIL_ACCORD = 12_000, 4, 0.75
ESSAIS, THREADS, REPONSE_MAX = 3, 10, 1_500

POINTS = {"sujet_ia": 2, "incident_france": 2, "obligation": 2, "mouvement": 2, "risque": 1, "chiffre": 1,
          "effet_limite": -1, "promotion": -3}
ACTION = {"aucune": 0, "a_prevoir": 1, "immediate": 2}
PAYANT = ("non", "lisible", "illisible")
FICHE = ("essentiel", "passage", "consequence", "faits")


# --- Données ---------------------------------------------------------------------------------------------------------

def lire_csv(nom):
    with open(JEU / f"{nom}.csv", encoding="utf-8-sig", newline="") as f:
        return {ligne["id"]: ligne for ligne in csv.DictReader(f)}


def lire_technologies():
    liste, noms = os.environ.get("TECHNOLOGIES_SUIVIES", ""), []
    if not liste.strip():
        sys.exit("Aucune technologie suivie : définissez TECHNOLOGIES_SUIVIES (mode d'emploi en tête du fichier).")
    for ligne in liste.splitlines():
        if ligne.strip() and not ligne.lstrip().startswith("#"):
            nom, _, autres = ligne.partition(":")
            noms += [n.strip() for n in [nom, *autres.split(",")] if n.strip()]
    return noms


def lire_consigne():
    """La consigne de notation de docs/notes-plan.md : la partie fixe, puis la phrase qui suit l'article."""
    notes = (RACINE / "docs/notes-plan.md").read_text(encoding="utf-8")
    bloc = notes.split("### Prompt de notation", 1)[1].split("```text\n", 1)[1].split("\n```", 1)[0]
    fixe, reste = bloc.split("\n<article>\n", 1)
    return fixe.strip(), reste.split("</article>", 1)[1].strip()


def criteres_de_fiche(f):
    """Les réponses écrites par Claude dans fiches.csv, au format de celles du modèle."""
    r = {c: f[c] == "oui" for c in POINTS}
    r["action"] = {"0": "aucune", "1": "a_prevoir", "2": "immediate"}[f["action"]]
    r["hors_perimetre"] = f["hors_perimetre"] == "oui"
    r["payant"] = f["payant"] or "non"
    r["produit"] = f["produit_attaque"]
    return r


# --- Calcul de la note (spec 002, FR-001, FR-040, FR-041) ---------------------------------------------------------------

def noter(r, technologies):
    """Renvoie (note, détail). Note 0 : article exclu. Le plafond de FR-037 ne change pas la décision : non appliqué."""
    if r["hors_perimetre"]:
        return 0, "hors périmètre"
    if r["payant"] == "illisible":
        return 0, "payant illisible"
    if r["produit"].strip():
        if any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", r["produit"], re.I) for t in technologies):
            return 5, f"produit ({r['produit']})"
        if not (r["sujet_ia"] or r["incident_france"]):
            return 2, f"produit ({r['produit']})"
    remplis = [(c, p) for c, p in POINTS.items() if r[c]]
    if ACTION[r["action"]]:
        remplis.append((f"action {r['action']}", ACTION[r["action"]]))
    total = sum(p for _, p in remplis)
    note = 1 if total <= 0 else 2 if total == 1 else 3 if total == 2 else 4 if total <= 4 else 5
    return note, " ".join(f"{c} {p:+d}" for c, p in remplis) + f" = {total}"


# --- Texte des articles --------------------------------------------------------------------------------------------------

def nettoyer(texte):
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    texte = "".join(c for c in texte if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf"))
    return re.sub(r"<(\s*/?\s*article)", r"‹\1", texte, flags=re.I)


def couper(texte):
    if len(texte) <= TEXTE_MAX:
        return texte
    texte = texte[:TEXTE_MAX]
    fin = max(texte.rfind(s) for s in (". ", ".\n", "! ", "? "))
    return texte[:fin + 1] if fin > TEXTE_MAX * 0.8 else texte


def telecharger(url):
    import feedparser
    if not url.startswith(("http://", "https://")):
        raise ValueError("adresse non http")
    requete = urllib.request.Request(url, headers={
        "User-Agent": feedparser.USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.5",
        "Accept-Encoding": "gzip, deflate"})
    debut, morceaux, taille = time.monotonic(), [], 0
    with urllib.request.urlopen(requete, timeout=15) as reponse:
        while morceau := reponse.read(65_536):
            morceaux.append(morceau)
            taille += len(morceau)
            if time.monotonic() - debut > 15 or taille > 10_000_000:
                raise TimeoutError("page trop longue à lire")
        encodage = reponse.headers.get("Content-Encoding", "")
    page = b"".join(morceaux)
    if encodage == "gzip":
        return gzip.decompress(page)
    return zlib.decompress(page) if encodage == "deflate" else page


def suites(texte):
    mots = re.findall(r"\w+", texte.lower())
    return {tuple(mots[i:i + 4]) for i in range(len(mots) - 3)}


def extraire(page):
    """Texte de la page, ou None s'il est vide ou si le contrôle de FR-021 le juge mauvais."""
    import trafilatura
    texte = trafilatura.extract(page, output_format="markdown", include_comments=False, include_tables=True) or ""
    base = trafilatura.baseline(page)[1] or ""
    a, b = suites(texte), suites(base)
    if a and b and len(base) > len(texte) and len(a & b) / min(len(a), len(b)) < 0.10:
        return None
    return texte.strip() or None


def lire_texte(article, cache):
    """Renvoie {"origine": page | flux | titre, "texte", "erreur"}."""
    fichier = cache / f"{article['id']}.json" if cache else None
    if fichier and fichier.exists():
        return json.loads(fichier.read_text(encoding="utf-8"))
    erreur = ""
    try:
        texte = extraire(telecharger(article["url"]))
        erreur = "" if texte else "aucun texte fiable dans la page"
    except Exception as e:  # une page refusée ou illisible est remplacée par le résumé du flux, avec sa cause
        texte, erreur = None, f"{type(e).__name__}: {e}"[:200]
    origine = "page" if texte else "flux" if article["resume"].strip() else "titre"
    lu = {"origine": origine, "texte": couper(nettoyer(texte or article["resume"])), "erreur": erreur}
    if fichier:
        fichier.write_text(json.dumps(lu, ensure_ascii=False), encoding="utf-8")
    return lu


# --- Appels à OpenRouter ---------------------------------------------------------------------------------------------------

class Fatale(Exception):
    """Erreur qui condamne les appels suivants : clé, crédits, modèle."""


def requete_api(chemin, cle, corps=None, delai=120):
    requete = urllib.request.Request(
        API + chemin, data=json.dumps(corps).encode() if corps else None,
        headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=delai) as r:
            reponse = json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read()).get("error", {})
        except ValueError:
            return e.code, {"message": e.reason}
    if isinstance(reponse, dict) and reponse.get("error"):
        return int(reponse["error"].get("code") or 500), reponse["error"]
    return 200, reponse


def valider(contenu):
    """Lit la réponse du modèle. Un critère absent ou une valeur imprévue est un échec (FR-003)."""
    contenu = re.sub(r"^```(?:json)?\s*|\s*```$", "", (contenu or "").strip())
    r = json.loads(contenu)
    if not isinstance(r, dict):
        raise ValueError("la réponse n'est pas un objet")
    for c in (*POINTS, "hors_perimetre"):
        if not isinstance(r.get(c), bool):
            raise ValueError(f"critère {c} absent ou invalide")
    if r.get("action") not in ACTION or r.get("payant") not in PAYANT or not isinstance(r.get("produit"), str):
        raise ValueError("action, payant ou produit absent ou invalide")
    for c in FICHE:
        r[c] = r[c].strip() if isinstance(r.get(c), str) else ""
    return r


def interroger(article, lu, consigne, options, cle, arret):
    fixe, fin = consigne
    corps = {
        "model": options.modele, "max_tokens": options.reponse_max,
        "reasoning": {"effort": options.raisonnement}, "response_format": {"type": "json_object"},
        "provider": {"require_parameters": True},
        "messages": [
            {"role": "system", "content": fixe},
            {"role": "user", "content": f"<article>\nTitre : {nettoyer(article['titre'])}\nSource : {article['source']}\n"
                                        f"Contenu : {lu['texte']}\n</article>\n\n{fin}"}]}
    if options.temperature:  # refusée par certains modèles, dont Mistral 5 Flash
        corps["temperature"] = 0
    if options.fournisseur:
        corps["provider"] |= {"order": [options.fournisseur], "allow_fallbacks": False}
    erreur = ""
    for essai in range(ESSAIS):
        if arret.is_set():
            return {"erreur": "appels arrêtés"}
        if essai:
            time.sleep(3 * 2 ** essai)
        debut = time.monotonic()
        try:
            code, reponse = requete_api("/chat/completions", cle, corps, 120 if options.raisonnement == "none" else 420)
        except (OSError, ValueError) as e:
            erreur = f"{type(e).__name__}: {e}"[:200]
            continue
        if code != 200:
            erreur = f"{code} {reponse.get('message', '')}"[:200]
            meta = reponse.get("metadata") or {}
            en_vol = code == 402 and meta.get("limit_source") == "openrouter_in_flight_budget"
            refus = code == 403 and meta.get("error_type") in ("content_policy_violation", "refusal")
            if code in (401, 402, 403, 404) and not en_vol and not refus:
                arret.set()
                raise Fatale(erreur)
            if code == 400 or refus:
                break
            continue
        choix = reponse["choices"][0]
        mesures = {"usage": reponse.get("usage") or {}, "fournisseur": reponse.get("provider", "?"),
                   "modele": reponse.get("model", "?"),
                   "duree": round(time.monotonic() - debut, 1)}
        try:
            if choix.get("finish_reason") == "length":
                raise ValueError("réponse coupée")
            return {"reponse": valider(choix["message"].get("content")), **mesures}
        except ValueError as e:  # contenu invalide : échec, sans nouvelle tentative
            return {"erreur": f"réponse invalide : {e}"[:200], **mesures}
    return {"erreur": erreur}


def simplifier(texte):
    texte = unicodedata.normalize("NFKC", texte).lower()
    texte = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texte)
    texte = re.sub(r"[’‘ʼ`´]", "'", texte)
    return " ".join(re.sub(r"[«»“”„\"*_#>|\\]", " ", texte).split())


def passage_trouve(passage, texte):
    passage = simplifier(passage).strip(" .…")
    return len(passage.split()) >= 5 and passage in simplifier(texte)


# --- Résultats -------------------------------------------------------------------------------------------------------------

def compte(ids, notes, articles):
    justes = sum((notes[i] >= NOTE_MIN) == (int(articles[i]["note_fiche"]) >= NOTE_MIN) for i in ids if i in notes)
    return f"{justes:>4}/{len(ids)} ({justes / len(ids):.0%})" if ids else "—"


def afficher(resultats, articles, fiches, veille, technologies):
    ids = list(articles)
    difficiles = [i for i in ids if veille[i]["strate"] == "cas difficile"]
    hasard = [i for i in ids if i not in difficiles]
    regle = {i: noter(criteres_de_fiche(fiches[i]), technologies)[0] for i in ids}
    ancienne = {i: int(re.sub(r"\D", "", veille[i]["note_veille"])) for i in ids}
    series = [("Règle, critères de Claude", regle), ("veille", ancienne), ("Ne rien publier", dict.fromkeys(ids, 0))]
    if resultats:
        series.insert(0, ("MODÈLE TESTÉ", {i: r["note"] for i, r in resultats.items() if "note" in r}))
    print(f"\n{'Accord sur « paraît ou non »':<30}{'difficiles':>16}{'au hasard':>16}{'total':>18}")
    for nom, notes in series:
        print(f"{nom:<30}{compte(difficiles, notes, articles):>16}{compte(hasard, notes, articles):>16}"
              f"{compte(ids, notes, articles):>18}")
    if not resultats:
        return
    notes = series[0][1]
    echecs = [i for i in ids if i not in notes]
    justes = sum((notes[i] >= NOTE_MIN) == (int(articles[i]["note_fiche"]) >= NOTE_MIN) for i in notes)
    verdict = "ATTEINT" if justes / len(ids) >= SEUIL_ACCORD else "NON ATTEINT"
    print(f"\nSC-008 (75 % au moins) : {verdict}. Un échec d'appel compte comme un désaccord : {len(echecs)} échec(s).")
    for i in echecs:
        print(f"  {i} {resultats[i]['erreur']}")

    print("\nCritère : accord avec les réponses de Claude, oui en trop, oui manquants")
    lus = {i: resultats[i]["reponse"] for i in notes}
    ref = {i: criteres_de_fiche(fiches[i]) for i in notes}
    tests = {c: (lambda r, c=c: r[c]) for c in (*POINTS, "hors_perimetre")}
    tests |= {"action (toutes)": lambda r: r["action"] != "aucune", "action immédiate": lambda r: r["action"] == "immediate",
              "payant illisible": lambda r: r["payant"] == "illisible", "produit": lambda r: bool(r["produit"].strip())}
    for nom, test in tests.items():
        trop = [i for i in notes if test(lus[i]) and not test(ref[i])]
        manque = [i for i in notes if test(ref[i]) and not test(lus[i])]
        print(f"  {nom:<18}{len(notes) - len(trop) - len(manque):>4}/{len(notes)}   +{len(trop):<4}−{len(manque)}")

    for titre, garde in (("Paraissent à tort", True), ("Écartés à tort", False)):
        faux = [i for i in notes if (notes[i] >= NOTE_MIN) == garde
                and (int(articles[i]["note_fiche"]) >= NOTE_MIN) != garde]
        print(f"\n{titre} : {len(faux)}")
        for i in faux:
            print(f"  {i} vous {articles[i]['note_fiche']}, modèle {notes[i]}, règle {regle[i]} | "
                  f"{articles[i]['titre'][:70]} | {resultats[i]['detail']}")

    usages = [r["usage"] for r in resultats.values() if r.get("usage")]
    somme = lambda f: sum(f(u) or 0 for u in usages)
    entree, sortie = somme(lambda u: u.get("prompt_tokens")), somme(lambda u: u.get("completion_tokens"))
    cache = somme(lambda u: (u.get("prompt_tokens_details") or {}).get("cached_tokens"))
    pense = somme(lambda u: (u.get("completion_tokens_details") or {}).get("reasoning_tokens"))
    cout = somme(lambda u: u.get("cost"))
    fiches_ok = [r for r in resultats.values() if r.get("reponse", {}).get("essentiel")]
    print(f"\nCoût : {cout:.4f} $ | tokens envoyés {entree} (dont {cache} en cache), reçus {sortie} (dont {pense} de raisonnement)")
    print(f"Textes : {dict(Counter(r['origine'] for r in resultats.values()))}")
    print(f"Phrase de preuve retrouvée : {sum(r['passage_trouve'] for r in fiches_ok)}/{len(fiches_ok)} éléments stratégiques")
    print(f"Modèles ayant répondu : {dict(Counter(r.get('modele', 'échec') for r in resultats.values()).most_common())}")
    print(f"Fournisseurs : {dict(Counter(r.get('fournisseur', 'échec') for r in resultats.values()).most_common())}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--modele", default=MODELE)
    p.add_argument("--fournisseur", help="impose un fournisseur OpenRouter, par exemple deepseek")
    p.add_argument("--raisonnement", default="none", help="none (défaut), low, high…")
    p.add_argument("--reponse-max", type=int, default=REPONSE_MAX, help="à augmenter si le raisonnement est actif")
    p.add_argument("--cache", type=Path, help="dossier des textes lus, hors du dépôt")
    p.add_argument("--sortie", type=Path, help="fichier JSON des réponses")
    p.add_argument("--verifier", action="store_true")
    p.add_argument("--pages", action="store_true")
    options = p.parse_args()

    articles, fiches, veille = lire_csv("articles"), lire_csv("fiches"), lire_csv("notes-veille")
    technologies, consigne = lire_technologies(), lire_consigne()
    if options.verifier:
        return afficher(None, articles, fiches, veille, technologies)

    cle = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not options.pages:
        if not cle and sys.stdin.isatty():
            cle = getpass.getpass("Clé OpenRouter (rien ne s'affiche, puis Entrée) : ").strip()
        if not cle:
            sys.exit("Aucune clé : définissez OPENROUTER_API_KEY ou lancez le script dans un terminal.")
        code, reponse = requete_api("/key", cle)
        if code != 200:
            sys.exit(f"Clé refusée : {code} {reponse.get('message', '')}")
        code, reponse = requete_api("/models", cle)
        if code != 200:
            sys.exit(f"Liste des modèles indisponible : {code} {reponse.get('message', '')}")
        modele = next((m for m in reponse["data"] if m["id"] == options.modele), None)
        if not modele:
            with urllib.request.urlopen(API + "/models", timeout=60) as r:
                publics = {m["id"] for m in json.loads(r.read())["data"]}
            if options.modele not in publics:
                sys.exit(f"Modèle inconnu d'OpenRouter : {options.modele}")
            sys.exit(f"{options.modele} existe, mais cette clé n'y a pas accès : elle voit {len(reponse['data'])} modèles sur "
                     f"{len(publics)}. Vérifier les fournisseurs et modèles autorisés (compte et guardrails de la clé).")
        niveaux = (modele.get("reasoning") or {}).get("supported_efforts")
        if niveaux and options.raisonnement not in niveaux:
            sys.exit(f"Niveau de raisonnement refusé par {options.modele} : choisir parmi {', '.join(niveaux)}")
        options.temperature = "temperature" in modele["supported_parameters"]

    if options.cache:
        options.cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(THREADS) as pool:
        textes = dict(zip(articles, pool.map(lambda a: lire_texte(a, options.cache), articles.values())))
    print(f"Textes lus : {dict(Counter(t['origine'] for t in textes.values()))}")
    if options.pages:
        for i, t in textes.items():
            if t["erreur"]:
                print(f"  {i} {articles[i]['source']} : {t['erreur']}")
        return

    arret, resultats, fatale = threading.Event(), {}, None
    with ThreadPoolExecutor(THREADS) as pool:
        appels = {i: pool.submit(interroger, articles[i], textes[i], consigne, options, cle, arret) for i in articles}
        for i, appel in appels.items():
            try:
                r = appel.result()
            except Fatale as e:
                fatale, r = e, {"erreur": str(e)}
            r["origine"] = textes[i]["origine"]
            if "reponse" in r:
                r["note"], r["detail"] = noter(r["reponse"], technologies)
                r["passage_trouve"] = passage_trouve(r["reponse"].pop("passage"), articles[i]["titre"] + "\n" + textes[i]["texte"])
            resultats[i] = r

    if options.sortie:
        options.sortie.parent.mkdir(parents=True, exist_ok=True)
        options.sortie.write_text(json.dumps({"modele": options.modele,
            "consigne": hashlib.sha256("\n".join(consigne).encode()).hexdigest()[:8], "raisonnement": options.raisonnement,
            "fournisseur": options.fournisseur, "date": time.strftime("%Y-%m-%d %H:%M"), "resultats": resultats},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Réponses enregistrées dans {options.sortie}")
    if fatale:
        sys.exit(f"Appels arrêtés : {fatale}")
    print(f"Modèle : {options.modele}, raisonnement : {options.raisonnement}")
    afficher(resultats, articles, fiches, veille, technologies)


if __name__ == "__main__":
    main()
