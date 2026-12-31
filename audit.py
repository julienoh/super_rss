"""Journal d'un run et liste des runs (spec 004). Format : contracts/journal.md."""

import logging
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import reglages
from collecte import Collecte, jour
from llm import Appel
from publication import PARIS, heure, lien, neutraliser
from resultat import DEGRADE, PUBLIE, Resultat, compter
from sujets import Evaluation

MODULES = ("collecte", "etat", "pages", "llm", "notation", "sujets", "publication", "run")
SANS_OBJET = "<p>Sans objet : le run s'est arrêté avant cette étape</p>"
ORIGINES = {"page": "page", "flux": "résumé du flux", "titre": "titre seul"}
CRITERES = {
    "sujet_ia": "sujet IA", "incident_france": "incident en France", "obligation": "obligation nouvelle", "mouvement": "mouvement stratégique",
    "risque": "risque", "chiffre": "chiffre", "effet_limite": "effet limité", "promotion": "promotion", "action a_prevoir": "action à prévoir",
    "action immediate": "action immédiate"}
STYLE = """:root { color-scheme: light dark }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 45rem; margin: 0 auto; padding: 0 1rem 2rem; overflow-wrap: anywhere }
h1 { font-size: 1.4rem } h2 { font-size: 1.15rem; display: inline } h3 { font-size: 1rem; margin-bottom: 0 }
summary { padding: .4rem 0; cursor: pointer } details details { margin-left: .5rem } p { margin: .5rem 0 }"""


@dataclass
class Erreur:
    heure: str
    etape: str
    message: str
    grave: bool


@dataclass
class Bilan:
    """Ce que présente le journal ; ce qui n'a pas eu lieu reste vide."""
    debut: datetime
    planifie: bool
    appels: list[Appel]
    technologies: int | None = None
    collecte: Collecte | None = None
    evaluation: Evaluation | None = None
    resultat: Resultat | None = None
    abandonnes: list[str] = field(default_factory=list)
    duree_collecte: float = 0
    erreurs: list[Erreur] = field(default_factory=list)


class Capture(logging.Handler):
    """Garde les avertissements et les erreurs des modules du projet (FR-009)."""

    def __init__(self, erreurs, cle):
        super().__init__(logging.WARNING)
        self.erreurs, self.cle = erreurs, cle

    def emit(self, trace):
        if trace.name in MODULES:
            message = trace.getMessage()
            self.erreurs.append(Erreur(f"{datetime.fromtimestamp(trace.created, PARIS):%H:%M:%S}", trace.name,
                                       message.replace(self.cle, "[clé]") if self.cle else message, trace.levelno >= logging.ERROR))


# --- Prix, nombres et durées ---

def additionner(appels):
    """(dollars, partiel ou non). Un appel en échec a pu être facturé : son prix absent rend le total partiel (FR-017)."""
    return sum(a.prix or 0 for a in appels), any(a.prix is None for a in appels)


def montant(prix, partiel):
    return f"{prix:.3f} $".replace(".", ",") + (", partiel" if partiel else "")


def milliers(nombre):
    return f"{nombre:,}".replace(",", "\u202f")


def duree(secondes):
    minutes, reste = divmod(int(secondes), 60)
    return f"{minutes} min {reste} s" if minutes else f"{reste} s"


# --- Mise en forme ; les textes reçus sont déjà neutralisés ---

def lignes(*textes):
    textes = [t for t in textes if t]
    return f"<p>{'<br>'.join(textes)}</p>" if textes else ""


def replier(titre, contenu):
    return f"<details><summary>{titre}</summary>{contenu}</details>"


def composer_page(titre, contenu):
    return (f'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8"><title>{titre}</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">'
            f"<style>{STYLE}</style></head><body><h1>{titre}</h1>{contenu}</body></html>\n")


# --- Journal, parties 1 à 4 ---

def nommer(article):
    return f"{neutraliser(article.source)} : {neutraliser(article.titre or article.adresse)}"


def publies(bilan):
    return bilan.evaluation.sujets if bilan.evaluation and bilan.resultat.valeur in (PUBLIE, DEGRADE) else []


def en_echec(notations):
    return [n for n in notations if n.etat.startswith("échec")]


def coupes(notations):
    return [n for n in notations if n.lecture.longueur > reglages.TEXTE_MAX]


def replis(notations):
    return [n for n in notations if n.lecture.origine != "page"]


def entete(bilan, maintenant):
    r = bilan.resultat
    return lignes(
        f"Début : {heure(bilan.debut)}", f"Durée : {duree((maintenant - bilan.debut).total_seconds())}",
        "Résultat : " + ", ".join(neutraliser(t) for t in (r.valeur, r.cause, r.detail) if t),
        f"Déclenchement : {'planifié' if bilan.planifie else 'à la demande'}", f"Sujets publiés : {len(publies(bilan))}",
        f"Coût : {montant(*additionner(bilan.appels))}")


def a_verifier(bilan):
    notations = bilan.evaluation.notations if bilan.evaluation else []
    sources = bilan.collecte.sources if bilan.collecte else []
    nombres = {
        "Notations en échec": len(en_echec(notations)),
        "Articles reportés": sum(n.etat == "reporté" for n in notations) + (len(bilan.collecte.reportes) if bilan.collecte else 0),
        "Articles abandonnés": len(bilan.abandonnes),
        "Textes coupés": len(coupes(notations)),
        "Replis sur le résumé ou le titre": len(replis(notations)),
        "Réponses coupées": sum(a.coupee for a in bilan.appels),
        "Phrases de preuve introuvables": sum(bool(n.essentiel) and not n.preuve for n in notations),
        "Sujets publiés sans élément stratégique": sum(not s.strategique for s in publies(bilan))}
    points = [f"{nom} : {nombre}" for nom, nombre in nombres.items() if nombre]
    for etat, nom in (("défaillante", "Sources défaillantes"), ("muette", "Sources muettes"), ("en erreur", "Sources en erreur")):
        if noms := [neutraliser(s.source.nom) for s in sources if s.etat == etat]:
            points.append(f"{nom} : {', '.join(noms)}")
    if len(bilan.appels) > 1 and not any(a.cache for a in bilan.appels):
        points.append("Cache jamais utilisé")
    messages = {grave: [f"{e.heure}, {e.etape} : {neutraliser(e.message)}" for e in bilan.erreurs if e.grave == grave] for grave in (True, False)}
    if not points and not bilan.erreurs:
        return lignes("Rien à signaler")
    return lignes(*points) + lignes(*messages[True]) + (
        replier(f"Avertissements ({len(messages[False])})", lignes(*messages[False])) if messages[False] else "")


def articles(bilan):
    if not bilan.collecte:
        return SANS_OBJET
    comptes = bilan.collecte.comptes
    texte = lignes(*(f"{nom} : {comptes[cle]}" for nom, cle in (
        ("Récupérés dans la fenêtre", "récupérés"), ("Déjà traités", "déjà traités"), ("Mis à jour", "mis à jour"), ("Doublons", "doublons"),
        ("Déjà abandonnés", "abandonnés"))))
    if not (e := bilan.evaluation):
        return texte
    etats = Counter(n.etat for n in e.notations)
    motifs = Counter(n.cause for n in e.notations if n.etat == "exclu")
    notes = Counter(n.note for n in e.notations if n.etat == "noté")
    tous = [*e.sujets, *e.archives, *e.ecartes]
    return texte + lignes(
        f"Reportés : {etats['reporté'] + len(bilan.collecte.reportes)}",
        f"Exclus : {etats['exclu']}" + (f" ({', '.join(f'{neutraliser(m)} : {n}' for m, n in motifs.items())})" if motifs else ""),
        f"Notés : {etats['noté']}", f"En échec : {len(en_echec(e.notations))}", f"Abandonnés pendant ce run : {len(bilan.abandonnes)}",
    ) + lignes(*(f"Note {n} : {notes[n]}" for n in range(5, 0, -1))) + lignes(
        f"Articles regroupés : {sum(len(s.nouveaux) for s in tous if len(s.nouveaux) > 1)}",
        f"Sujets relevés par le nombre de sources : {sum(s.note > s.nouveaux[0].note for s in tous)}",
        f"Sujets retenus : {len(e.sujets)} ({compter(sum(len(s.nouveaux) for s in e.sujets), 'article', 'articles')})",
        f"Sujets écartés par le plafond : {len(e.ecartes)}",
        f"Sujets rapprochés d&#x27;un sujet ancien : {sum(bool(s.publie) for s in tous)}", f"Sujets publiés : {len(publies(bilan))}")


def depense(bilan):
    def bloc(nom, appels):
        # Les tentatives d'un même appel portent sur les mêmes articles.
        tentatives = len(appels) - len({(a.role, *a.objet) for a in appels})
        envoyes, cache, recus, raisonnement = (sum(getattr(a, c) for a in appels) for c in ("envoyes", "cache", "recus", "raisonnement"))
        return f"<h3>{nom}</h3>" + lignes(
            appels and f"Modèle : {', '.join(sorted({neutraliser(a.modele) for a in appels}))}",
            f"Appels : {len(appels)}, dont {compter(tentatives, 'nouvelle tentative', 'nouvelles tentatives')}",
            f"Tokens envoyés : {milliers(envoyes)}, dont {milliers(cache)} lus dans le cache ({cache / envoyes if envoyes else 0:.0%})".replace("%", " %"),
            f"Tokens reçus : {milliers(recus)}, dont {milliers(raisonnement)} de raisonnement", f"Prix : {montant(*additionner(appels))}")

    roles = defaultdict(list)
    for a in bilan.appels:
        roles[a.role].append(a)
    prix, partiel = additionner(bilan.appels)
    sujets = publies(bilan)
    return "".join(bloc(role, appels) for role, appels in roles.items()) + bloc("Total", bilan.appels) + lignes(
        sujets and f"Coût moyen par sujet publié : {montant(prix / len(sujets), partiel)}")


# --- Journal, parties 5 à 9 ---

def textes(bilan):
    if not bilan.evaluation:
        return SANS_OBJET
    notations = bilan.evaluation.notations
    longs, sans_page = coupes(notations), replis(notations)
    return lignes(f"Pages lues : {len(notations) - len(sans_page)}", f"Limite de longueur : {milliers(reglages.TEXTE_MAX)} caractères") + lignes(
        f"Textes coupés : {len(longs)}",
        *(f"{nommer(n.article)}, {milliers(n.lecture.longueur)} caractères, {100 * len(n.lecture.texte) // n.lecture.longueur} % conservés"
          for n in longs)) + lignes(
        f"Replis : {len(sans_page)}",
        *(f"{nommer(n.article)}, {ORIGINES[n.lecture.origine]}, {neutraliser(n.lecture.cause)}" for n in sans_page))


def sources(bilan):
    if not bilan.collecte:
        return SANS_OBJET
    retenus = Counter(n.article.source for s in (bilan.evaluation.sujets if bilan.evaluation else []) for n in s.nouveaux)
    return lignes(*(", ".join(filter(None, (f"{neutraliser(s.source.nom)} : {s.etat}", neutraliser(s.erreur), f"{s.recuperes} récupérés",
                                            f"{retenus[s.source.nom]} retenus"))) for s in bilan.collecte.sources))


def durees(bilan, maintenant):
    etapes = ({"collecte": bilan.duree_collecte} if bilan.collecte else {}) | (bilan.evaluation.durees if bilan.evaluation else {})
    return lignes(*(f"{etape} : {duree(s)}" for etape, s in (etapes | {"total": (maintenant - bilan.debut).total_seconds()}).items()))


def expliquer(notation):
    """« Sujet IA +2, mouvement stratégique +2 = 4 points, note 4 »."""
    note = notation.note_origine or notation.note
    if produit := re.fullmatch(r"produit \((.*)\)", notation.calcul, re.DOTALL):
        texte = f"Produit attaqué : {neutraliser(produit[1])}, note {note}"
    else:
        criteres, _, total = notation.calcul.rpartition("= ")
        remplis = ", ".join(f"{CRITERES.get(c, c)} {points}" for c, points in re.findall(r"([a-z]\w*(?: \w+)?) ([+-]\d+)", criteres))
        remplis = remplis[:1].upper() + remplis[1:] or "Aucun critère"
        texte = f"{remplis} = {total} {'point' if total in ('-1', '0', '1') else 'points'}, note {note}"
    return texte + (f", ramenée à {notation.note} sans élément stratégique" if notation.note_origine else "")


def decrire_appel(a):
    prix = "prix inconnu" if a.prix is None else f"{a.prix:.5f} $".replace(".", ",")
    return (f"Appel : {neutraliser(a.modele)}, {milliers(a.envoyes)} tokens envoyés, dont {milliers(a.cache)} lus dans le cache, "
            f"{milliers(a.recus)} reçus, {prix}" + (f", {neutraliser(a.erreur)}" if a.erreur else ""))


def detail(bilan):
    e = bilan.evaluation
    if not e:
        return lignes(*(f"{a.role}, {decrire_appel(a)}" for a in bilan.appels)) or SANS_OBJET
    par_objet = defaultdict(list)
    for a in bilan.appels:
        par_objet[a.role, *a.objet].append(decrire_appel(a))
    sorts = {n.article.identifiant: (s, sort) for sort, liste in (("retenu", e.sujets), ("archivé", e.archives), ("écarté par le plafond", e.ecartes))
             for s in liste for n in s.nouveaux}

    def bloc(n):
        a = n.article
        appels = par_objet["notation", a.identifiant]
        titre = neutraliser(a.titre or a.adresse)
        origine = f"Texte : {ORIGINES[n.lecture.origine]}, {milliers(n.lecture.longueur)} caractères"
        if n.etat != "noté":
            abandon = ", article abandonné" if a.identifiant in bilan.abandonnes else ""
            return replier(f"{n.etat} : {neutraliser(n.cause)}{abandon} - {titre}", lignes(lien(a.adresse, a.source), origine, *appels))
        s, sort = sorts[a.identifiant]
        return replier(f"{n.note}/5 - {titre}", lignes(
            lien(a.adresse, a.source), expliquer(n), n.payant and "Article payant",
            n.essentiel and f"Élément stratégique : {neutraliser(n.essentiel)}",
            n.consequence and f"Conséquence explicite : {neutraliser(n.consequence)}", n.faits and f"Faits : {neutraliser(n.faits)}",
            n.essentiel and f"Phrase de preuve : {'trouvée' if n.preuve else 'introuvable'}", origine,
            f"Sujet : {neutraliser(s.titre)}, note {s.note}, {compter(s.sources, 'source', 'sources')}, {sort}"
            + (f", suite de « {neutraliser(s.publie['titre'])} »" if s.publie else ""), *appels))

    notes = sorted((n for n in e.notations if n.etat == "noté"), key=lambda n: -n.note)
    regroupement = [decrire_appel(a) for a in bilan.appels if a.role == "regroupement"]
    return "".join(map(bloc, notes)) + lignes(
        f"Regroupement : {neutraliser(e.regroupement) or ('correct' if regroupement else 'aucun appel')}", *regroupement) + "".join(
        lignes(f"Lot {i}, {neutraliser(resultat)} : {' | '.join(neutraliser(s.titre) for s in lot)}",
               *par_objet["synthese", *(n.article.identifiant for s in lot for n in s.nouveaux)]) for i, (lot, resultat) in enumerate(e.lots, 1)) + "".join(
        bloc(n) for n in e.notations if n.etat != "noté") + lignes(
        *(f"reporté : {neutraliser(motif)} - {nommer(a)}" for a, motif in bilan.collecte.reportes))


def valeurs(bilan):
    version = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=Path(__file__).parent).stdout.strip()
    technologies = "inconnu" if bilan.technologies is None else bilan.technologies
    return lignes(f"Version du code : {version}", f"Noms de technologies suivies : {technologies}") + lignes(
        *(f"{nom} : {neutraliser(str(valeur))}" for nom, valeur in vars(reglages).items() if nom.isupper()))


def composer_journal(bilan, maintenant):
    """(nom du fichier, page). `maintenant` : fin du run."""
    prix, partiel = additionner(bilan.appels)
    visibles = (("En-tête", entete(bilan, maintenant)), ("À vérifier", a_verifier(bilan)), ("Articles", articles(bilan)), ("Dépense", depense(bilan)))
    repliees = (("Textes", textes(bilan)), ("Sources", sources(bilan)), ("Durées", durees(bilan, maintenant)), ("Détail des appels", detail(bilan)),
                ("Réglages", valeurs(bilan)))
    contenu = "".join(f"<h2>{i}. {titre}</h2>{texte}" for i, (titre, texte) in enumerate(visibles, 1))
    contenu += "".join(replier(f"<h2>{i}. {titre}</h2>", texte) for i, (titre, texte) in enumerate(repliees, len(visibles) + 1))
    return (f"{bilan.debut.astimezone(PARIS):%Y-%m-%d_%Hh%M}_{prix:.3f}-USD{'-prix-partiel' if partiel else ''}.html",
            composer_page(f"Journal du {heure(bilan.debut)} ({montant(prix, partiel)})", contenu))


# --- Liste des runs ---

def adresse_journal(nom):
    return f"{reglages.ADRESSE_SITE}{reglages.JOURNAUX}/{nom}"


def composer_liste(runs):
    total = montant(sum(r["prix"] for r in runs), any(r["partiel"] for r in runs))
    return composer_page("Runs de super_rss", lignes(f"Coût des {reglages.JOURS_RUNS} derniers jours : {total}") + "".join(
        lignes(f"{heure(datetime.fromisoformat(r['date']))} · {r['resultat']}",
               f"{r['notes']} notés, {r['retenus']} retenus · {montant(r['prix'], r['partiel'])} · "
               + (lien(adresse_journal(r["journal"]), "Journal") if "journal" in r else "journal absent")) for r in reversed(runs)))


def purger(dossier, maintenant):
    """D'après la date du nom, et non la liste : un état illisible la viderait, et tous les journaux avec elle."""
    for journal in dossier.glob("*.html"):
        try:
            date_journal = date.fromisoformat(journal.name[:10])
        except ValueError:
            continue  # Fichier étranger : il ne doit pas faire échouer un run déjà payé.
        if (jour(maintenant) - date_journal).days > reglages.JOURS_RUNS:
            journal.unlink()
