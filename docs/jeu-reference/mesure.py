# /// script
# requires-python = ">=3.12"
# dependencies = ["trafilatura==2.4.0", "feedparser>=6"]
# ///
"""Mesure l'accord d'un modèle de notation avec les notes du propriétaire (spec 002, SC-008).

Usage :
  uv run docs/jeu-reference/mesure.py --verifier           calcul des points seul, sans réseau
  uv run docs/jeu-reference/mesure.py --pages --cache DIR  lit les pages, sans appel payant
  uv run docs/jeu-reference/mesure.py --cache DIR          mesure complète, 105 appels
  uv run docs/jeu-reference/mesure.py --groupes 5          regroupement, 5 appels, sans liste des technologies
  uv run docs/jeu-reference/mesure.py --consignes DIR      essaie d'autres consignes que prompts/, même avec --groupes

Seuls comptent les articles sans produit attaqué d'après fiches.csv : pour les autres, la liste des technologies fixe la note.

Les technologies suivies sont lues dans TECHNOLOGIES_SUIVIES, au format du secret GitHub (spec 002, FR-041) : une par ligne,
« Nom : autre nom, autre nom », « # » pour un commentaire. Pour les lire dans un fichier, à placer hors du dépôt :
  TECHNOLOGIES_SUIVIES="$(cat FICHIER)" uv run docs/jeu-reference/mesure.py --verifier

La clé est lue dans OPENROUTER_API_KEY ou, à défaut, demandée au lancement. Le texte des articles n'est gardé que dans --cache, à placer hors du dépôt.
"""

import argparse
import csv
import getpass
import hashlib
import json
import logging
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

JEU = Path(__file__).resolve().parent
sys.path.insert(0, str(JEU.parent.parent))

import llm
import notation
import pages
import reglages
import sujets
from collecte import Article

NOTE_MIN, SEUIL_ACCORD = reglages.NOTE_MIN, 0.75
FICHES_REGROUPEMENT = JEU / "mesures" / "mistral-5-nano-raisonnement-low-consigne2.json"  # déjà payées


# --- Données ---------------------------------------------------------------------------------------------------------

def lire_csv(nom):
    with open(JEU / f"{nom}.csv", encoding="utf-8-sig", newline="") as f:
        return {ligne["id"]: ligne for ligne in csv.DictReader(f)}


def criteres_de_fiche(f):
    """Les réponses écrites par Claude dans fiches.csv, au format de celles du modèle."""
    r = {c: f[c] == "oui" for c in reglages.POINTS}
    r["action"] = {"0": "aucune", "1": "a_prevoir", "2": "immediate"}[f["action"]]
    r["hors_perimetre"] = f["hors_perimetre"] == "oui"
    r["payant"] = f["payant"] or "non"
    r["produit"] = f["produit_attaque"]
    return r


def noter(reponse, technologies):
    """(note, détail) ; note 0 : article exclu. Sans la limite de FR-037, qui ne change pas la décision."""
    if motif := notation.exclusion(reponse):
        return 0, motif
    return notation.calculer(reponse, technologies)


# --- Lecture et notation, avec le code du pipeline -----------------------------------------------------------------------

def lire_texte(article, cache, depart):
    """Lecture de la page, gardée dans `cache`."""
    fichier = cache / f"{article.identifiant}.json" if cache else None
    if fichier and fichier.exists():
        lu = json.loads(fichier.read_text(encoding="utf-8"))
        return pages.Lecture(lu["texte"], lu["origine"], lu["erreur"], len(lu["texte"]))
    lecture = pages.lire_page(article, depart)
    if fichier:
        lu = {"origine": lecture.origine, "texte": lecture.texte, "erreur": lecture.cause}
        fichier.write_text(json.dumps(lu, ensure_ascii=False), encoding="utf-8")
    return lecture


def interroger(article, lecture, technologies, appels):
    try:
        reponse = notation.interroger(article, lecture, appels)
    except llm.EchecAppel as e:
        return {"erreur": str(e)}
    for champ in (*reglages.FICHE, "passage"):
        reponse[champ] = llm.ligne(reponse[champ]) if isinstance(reponse.get(champ), str) else ""
    note, detail = noter(reponse, technologies)
    trouve = notation.passage_trouve(reponse.pop("passage"), f"{article.titre}\n{lecture.texte}")
    return {"reponse": reponse, "note": note, "detail": detail, "passage_trouve": trouve}


# --- Regroupement, d'après les réponses du propriétaire (spec 002, SC-004) -----------------------------------------------

def lire_etiquettes():
    """Article -> événement. Un article que le propriétaire a séparé des autres garde son propre identifiant."""
    etiquettes = {}
    for evenement, e in lire_csv("evenements").items():
        reunis = {"oui": e["articles"], "non": "", "en partie": e["commentaire"].split("pas")[0]}[e["meme_evenement"]]
        reunis = re.findall(r"R\d+", reunis)
        etiquettes |= {i: evenement if i in reunis else i for i in e["articles"].split()}
    return etiquettes


def lire_candidats():
    """Les articles à regrouper, avec leur fiche. Suivi ou non, un produit attaqué vaut au moins 2 : la liste est inutile."""
    reponses = json.loads(FICHES_REGROUPEMENT.read_text(encoding="utf-8"))["resultats"]
    candidats = []
    for i, a in lire_csv("articles").items():
        reponse = reponses[i].get("reponse")
        note = noter(reponse, [])[0] if reponse else 0
        if note >= reglages.NOTE_REGROUPEMENT:
            fiche = {c: reponse[c][:limite] for c, limite in reglages.FICHE.items()}
            candidats.append(notation.Notation(Article(i, a["titre"], a["url"], a["resume"], None, a["source"]),
                                               pages.Lecture("", "page", "", 0), note=note, **fiche))
    return candidats


def juger(groupes, etiquettes):
    """(événements réunis, événements dispersés, groupes mêlés). Les articles sans étiquette ne comptent pas."""
    groupes = [[i for i in g if i in etiquettes] for g in groupes]
    membres = Counter(etiquettes[i] for g in groupes for i in g)
    presents = Counter(e for g in groupes for e in {etiquettes[i] for i in g})
    a_reunir = [e for e in membres if membres[e] > 1]
    return (sorted(e for e in a_reunir if presents[e] == 1), sorted(e for e in a_reunir if presents[e] > 1),
            [g for g in groupes if len({etiquettes[i] for i in g}) > 1])


def mesurer_groupes(appels, essais):
    etiquettes, candidats = lire_etiquettes(), lire_candidats()
    with ThreadPoolExecutor(reglages.APPELS_SIMULTANES) as fils:
        obtenus = list(fils.map(lambda _: sujets.regrouper(candidats, [], appels), range(essais)))
    justes = total = meles = echecs = 0
    for n, (formes, cause) in enumerate(obtenus, 1):
        reunis, disperses, melanges = juger([[a.article.identifiant for a in s.nouveaux] for s in formes], etiquettes)
        total += len(reunis) + len(disperses)
        if cause:  # aucun groupe : l'essai compte comme une dispersion de tous les événements
            echecs += 1
            print(f"Essai {n} : ÉCHEC, {cause}")
            continue
        justes, meles = justes + len(reunis), meles + len(melanges)
        print(f"Essai {n} : {len(reunis)}/{len(reunis) + len(disperses)} événements réunis ; dispersés : {' '.join(disperses) or 'aucun'} ; "
              f"groupes mêlés : {' | '.join(' '.join(g) for g in melanges) or 'aucun'}")
    detail = appels.detail
    print(f"\nTOTAL : {justes}/{total} événements réunis ({justes / total:.0%}), {meles} groupe(s) mêlé(s), {echecs} échec(s), "
          f"{len(candidats)} articles par essai")
    print(f"Durée : {max(a.duree for a in detail):.1f} s au plus | tokens reçus : {max(a.recus for a in detail)} au plus | "
          f"coût : {sum(a.prix or 0 for a in detail):.4f} $")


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
    tests = {c: (lambda r, c=c: r[c]) for c in (*reglages.POINTS, "hors_perimetre")}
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

    appels = [a for r in resultats.values() for a in r["appels"]]
    entree, cache, sortie, pense, cout = (sum(a[c] or 0 for a in appels)
                                          for c in ("envoyes", "cache", "recus", "raisonnement", "prix"))
    fiches_ok = [r for r in resultats.values() if r.get("reponse", {}).get("essentiel")]
    print(f"\nCoût : {cout:.4f} $ | tokens envoyés {entree} (dont {cache} en cache), reçus {sortie} (dont {pense} de raisonnement)")
    print(f"Textes : {dict(Counter(r['origine'] for r in resultats.values()))}")
    print(f"Phrase de preuve retrouvée : {sum(r['passage_trouve'] for r in fiches_ok)}/{len(fiches_ok)} éléments stratégiques")
    print(f"Modèles ayant répondu : {dict(Counter(a['modele'] for a in appels if not a['erreur']).most_common())}")
    print(f"Fournisseurs : {dict(Counter(a['fournisseur'] for a in appels if not a['erreur']).most_common())}")


def ouvrir_appels(role, options, depart):
    cle = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not cle and sys.stdin.isatty():
        cle = getpass.getpass("Clé OpenRouter (rien ne s'affiche, puis Entrée) : ").strip()
    if not cle:
        sys.exit("Aucune clé : définissez OPENROUTER_API_KEY ou lancez le script dans un terminal.")
    appels = llm.Appels(cle, depart, {role: {
        "modele": options.modele, "fournisseur": options.fournisseur, "raisonnement": options.raisonnement,
        "reponse": options.reponse_max, "budget_raisonnement": 0}})
    appels.verifier()
    if appels.arret:
        sys.exit(1)
    return appels


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--modele", help="défaut : celui de reglages.py")
    p.add_argument("--fournisseur", help="impose un fournisseur OpenRouter, par exemple deepseek")
    p.add_argument("--raisonnement", help="none, low, high… ; défaut : reglages.py")
    p.add_argument("--reponse-max", type=int, help="taille totale, raisonnement compris ; défaut : reglages.py")
    p.add_argument("--cache", type=Path, help="dossier des textes lus, hors du dépôt")
    p.add_argument("--sortie", type=Path, help="fichier JSON des réponses")
    p.add_argument("--verifier", action="store_true")
    p.add_argument("--pages", action="store_true")
    p.add_argument("--groupes", type=int, metavar="ESSAIS", help="mesure le regroupement, ce nombre de fois")
    p.add_argument("--consignes", type=Path, help="dossier de consignes à essayer à la place de prompts/")
    options = p.parse_args()
    if options.groupes is not None and options.groupes < 1:
        p.error("--groupes demande au moins 1 essai")
    role = "regroupement" if options.groupes else "notation"
    config = reglages.ROLES[role]
    defauts = {"modele": config["modele"], "fournisseur": config.get("fournisseur"), "raisonnement": config["raisonnement"],
               "reponse_max": config["reponse"] + config["budget_raisonnement"]}
    for nom, valeur in defauts.items():
        if getattr(options, nom) is None:
            setattr(options, nom, valeur)
    if options.consignes:
        llm.PROMPTS = options.consignes
    logging.getLogger("notation").setLevel(logging.ERROR)  # chaque échec est déjà listé dans les résultats

    if options.groupes:
        print(f"Modèle : {options.modele}, raisonnement : {options.raisonnement}, consignes : {llm.PROMPTS}")
        appels = ouvrir_appels(role, options, datetime.now(timezone.utc))
        mesurer_groupes(appels, options.groupes)
        if appels.arret:
            sys.exit(f"Appels arrêtés : {appels.arret}")
        return

    articles, fiches, veille = lire_csv("articles"), lire_csv("fiches"), lire_csv("notes-veille")
    articles = {i: a for i, a in articles.items() if not fiches[i]["produit_attaque"].strip()}  # SC-008
    try:
        technologies = notation.lire_technologies(os.environ.get("TECHNOLOGIES_SUIVIES"))
    except notation.TechnologiesIllisibles as e:
        sys.exit(f"{e} : définissez TECHNOLOGIES_SUIVIES (mode d'emploi en tête du fichier).")
    if options.verifier:
        return afficher(None, articles, fiches, veille, technologies)

    depart = datetime.now(timezone.utc)
    if not options.pages:
        appels = ouvrir_appels(role, options, depart)

    if options.cache:
        options.cache.mkdir(parents=True, exist_ok=True)
    a_lire = [Article(i, a["titre"], a["url"], a["resume"], None, a["source"]) for i, a in articles.items()]
    with ThreadPoolExecutor(reglages.PAGES_SIMULTANEES) as fils:
        lectures = list(fils.map(lambda a: lire_texte(a, options.cache, depart), a_lire))
    print(f"Textes lus : {dict(Counter(lecture.origine for lecture in lectures))}")
    if options.pages:
        return

    with ThreadPoolExecutor(reglages.APPELS_SIMULTANES) as fils:
        resultats = dict(zip(articles, fils.map(lambda a, lu: interroger(a, lu, technologies, appels), a_lire, lectures)))
    for (i, r), lecture in zip(resultats.items(), lectures):
        r |= {"origine": lecture.origine, "appels": [asdict(a) for a in appels.detail if a.objet == [i]]}

    if options.sortie:
        fixe, propre = llm.composer("notation", {})
        consigne = f"{fixe}\n{propre.split('</article>', 1)[1].strip()}"
        options.sortie.parent.mkdir(parents=True, exist_ok=True)
        options.sortie.write_text(json.dumps({"modele": options.modele,
            "consigne": hashlib.sha256(consigne.encode()).hexdigest()[:8], "raisonnement": options.raisonnement,
            "fournisseur": options.fournisseur, "date": time.strftime("%Y-%m-%d %H:%M"), "resultats": resultats},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Réponses enregistrées dans {options.sortie}")
    if appels.arret:
        sys.exit(f"Appels arrêtés : {appels.arret}")
    print(f"Modèle : {options.modele}, raisonnement : {options.raisonnement}")
    afficher(resultats, articles, fiches, veille, technologies)


if __name__ == "__main__":
    main()
