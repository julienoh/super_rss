"""Résultat d'un run : une valeur parmi cinq et, pour un échec, sa cause et l'action attendue (spec 003)."""

from collections import Counter
from dataclasses import dataclass

from collecte import SourcesIllisibles
from llm import AppelsArretes
from notation import TechnologiesIllisibles

ECHEC, RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT = "échec", "rien de nouveau", "rien de pertinent"
DEGRADE, PUBLIE = "dégradé", "publié"

INTERNE = "erreur interne"
CAUSES = {  # exceptions attendues qui interrompent un run
    TechnologiesIllisibles: "liste des technologies absente ou vide",
    SourcesIllisibles: "fichier de sources illisible",
    AppelsArretes: "appels LLM arrêtés",
}
TOUTES_SOURCES = "toutes les sources en erreur"
AUCUNE_NOTE = "aucun article noté"
MOITIE_NOTATIONS = "plus de la moitié des notations en échec"
SYNTHESES = "toutes les synthèses en échec"
MOITIE_SOURCES = "plus de la moitié des sources en erreur, sans article retenu"

ATTENDRE = "attendre le prochain run ; si l'erreur persiste, vérifier "
ACTIONS = {
    CAUSES[TechnologiesIllisibles]: "remplir le secret TECHNOLOGIES_SUIVIES",
    CAUSES[SourcesIllisibles]: "corriger sources.opml",
    CAUSES[AppelsArretes]: "vérifier la clé, les crédits et les modèles réglés",
    INTERNE: "ouvrir l'exécution et corriger l'erreur",
    TOUTES_SOURCES: ATTENDRE + "les sources",
    MOITIE_SOURCES: ATTENDRE + "les sources",
    AUCUNE_NOTE: ATTENDRE + "le service LLM",
    MOITIE_NOTATIONS: ATTENDRE + "le service LLM",
    SYNTHESES: ATTENDRE + "le service LLM",
}


@dataclass
class Resultat:
    valeur: str
    cause: str = ""
    detail: str = ""


def interrompu(erreur):
    """Résultat d'un run arrêté par une exception. Le flux est public : une erreur imprévue n'y est pas détaillée."""
    if cause := CAUSES.get(type(erreur)):
        return Resultat(ECHEC, cause, str(erreur))
    return Resultat(ECHEC, INTERNE)


def compter(nombre, singulier, pluriel):
    return f"{nombre} {singulier if nombre == 1 else pluriel}"


def determiner(collecte, evaluation):
    """Première règle applicable de data-model.md (FR-007, FR-008)."""
    etats = Counter(n.etat for n in evaluation.notations)
    echecs = etats["échec de contenu"] + etats["échec du service"]
    notes = etats["noté"] + etats["exclu"]
    lots = [resultat for _, resultat in evaluation.lots]
    en_erreur, sources = sum(bool(s.erreur) for s in collecte.sources), len(collecte.sources)
    detail_sources = f"{en_erreur} sources en erreur sur {sources}"

    if evaluation.arret:
        return Resultat(ECHEC, CAUSES[AppelsArretes], evaluation.arret)
    if en_erreur == sources:
        return Resultat(ECHEC, TOUTES_SOURCES)
    if collecte.articles and not notes:
        return Resultat(ECHEC, AUCUNE_NOTE)
    if echecs > notes:
        return Resultat(ECHEC, MOITIE_NOTATIONS, f"{echecs} échecs sur {notes + echecs}")
    if lots and all(lot == "échec du service" for lot in lots):
        return Resultat(ECHEC, SYNTHESES)
    if 2 * en_erreur > sources and not evaluation.sujets:
        return Resultat(ECHEC, MOITIE_SOURCES, detail_sources)
    if not collecte.articles:
        return Resultat(RIEN_DE_NOUVEAU)

    details = [compter(echecs, "notation en échec", "notations en échec")] if echecs else []
    if not evaluation.sujets:
        if etats["reporté"]:
            details.append(compter(etats["reporté"], "article reporté", "articles reportés") + " faute de temps")
        return Resultat(RIEN_DE_PERTINENT, detail=", ".join(details))
    if evaluation.regroupement:
        details.append("regroupement en échec")
    if manques := sum(lot != "complet" for lot in lots):
        details.append(compter(manques, "lot de synthèse incomplet", "lots de synthèse incomplets") + " ou en échec")
    if 2 * en_erreur > sources:
        details.append(detail_sources)
    # Un report dû à un plafond ne dégrade pas le run, mais il est compté s'il l'est déjà.
    if etats["reporté"] or details and collecte.reportes:
        details.append(compter(etats["reporté"] + len(collecte.reportes), "article reporté", "articles reportés"))
    return Resultat(DEGRADE, detail=", ".join(details)) if details else Resultat(PUBLIE)
