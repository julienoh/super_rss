import unittest
from collections import Counter

import resultat
from collecte import Collecte, EtatSource, SourcesIllisibles
from faux_llm import article, noter
from flux import MAINTENANT, sources
from llm import AppelsArretes
from notation import Notation, TechnologiesIllisibles
from resultat import ACTIONS, DEGRADE, ECHEC, PUBLIE, RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT
from sujets import Evaluation, former


def collecte(articles=1, erreurs=0, total=42, reportes=0):
    bilans = [EtatSource(s, "en erreur" if i < erreurs else "correcte", "refus" if i < erreurs else "", 0, MAINTENANT)
              for i, s in enumerate(sources(*map(str, range(total))))]
    return Collecte([article(n) for n in range(articles)], [(article(n), "plafond du run") for n in range(reportes)], set(),
                    bilans, Counter())


def bilan(etats, retenus=1, lots=("complet",), **champs):
    """`etats` : état de notation → nombre d'articles."""
    notations = [Notation(article(n), None, etat) for etat, nombre in etats.items() for n in range(nombre)]
    return Evaluation(notations, [former([noter(n)]) for n in range(retenus)], lots=[([], lot) for lot in lots], **champs)


class Echecs(unittest.TestCase):
    def assertEchec(self, cause, *arguments, detail=None):
        r = resultat.determiner(*arguments)
        self.assertEqual((r.valeur, r.cause), (ECHEC, cause))
        self.assertIn(cause, ACTIONS)
        if detail is not None:
            self.assertEqual(r.detail, detail)

    def test_causes(self):
        self.assertEchec("appels LLM arrêtés", collecte(erreurs=42), bilan({"reporté": 1}, 0, (), arret="402 refus"), detail="402 refus")
        self.assertEchec("toutes les sources en erreur", collecte(0, erreurs=42), bilan({}, 0, ()))
        for etats in ({"reporté": 3}, {"échec de contenu": 1}, {"échec du service": 2, "reporté": 1}):
            self.assertEchec("aucun article noté", collecte(3), bilan(etats, 0, ()))
        self.assertEchec("plus de la moitié des notations en échec", collecte(50),
                         bilan({"noté": 20, "échec du service": 25, "échec de contenu": 5}), detail="30 échecs sur 50")
        self.assertEchec("toutes les synthèses en échec", collecte(), bilan({"noté": 1}, lots=["échec du service"] * 2))
        for articles, etats in ((0, {}), (5, {"noté": 5})):
            self.assertEchec("plus de la moitié des sources en erreur, sans article retenu", collecte(articles, erreurs=30),
                             bilan(etats, 0, ()), detail="30 sources en erreur sur 42")

    def test_moitie_des_notations(self):
        for etats, valeur in (({"noté": 5, "échec du service": 5}, DEGRADE), ({"noté": 4, "échec du service": 5}, ECHEC),
                              ({"noté": 1, "exclu": 4, "échec du service": 5}, DEGRADE),
                              ({"noté": 4, "échec du service": 5, "reporté": 9}, ECHEC)):
            with self.subTest(etats):
                self.assertEqual(resultat.determiner(collecte(10), bilan(etats)).valeur, valeur)

    def test_interrompu(self):
        for erreur, cause in ((TechnologiesIllisibles("vide"), "liste des technologies absente ou vide"),
                              (SourcesIllisibles("vide"), "fichier de sources illisible"),
                              (AppelsArretes("vide"), "appels LLM arrêtés")):
            r = resultat.interrompu(erreur)
            self.assertEqual((r.valeur, r.cause, r.detail), (ECHEC, cause, "vide"))
            self.assertIn(cause, ACTIONS)
        r = resultat.interrompu(KeyError("/chemin/prive"))
        self.assertEqual((r.valeur, r.cause, r.detail), (ECHEC, "erreur interne", ""))
        self.assertIn(r.cause, ACTIONS)


class AutresResultats(unittest.TestCase):
    def test_rien(self):
        self.assertEqual(resultat.determiner(collecte(0), bilan({}, 0, ())).valeur, RIEN_DE_NOUVEAU)
        r = resultat.determiner(collecte(5), bilan({"noté": 5}, 0, ()))
        self.assertEqual((r.valeur, r.detail), (RIEN_DE_PERTINENT, ""))
        r = resultat.determiner(collecte(5, reportes=9), bilan({"noté": 3, "échec du service": 1, "reporté": 2}, 0, ()))
        self.assertEqual((r.valeur, r.detail), (RIEN_DE_PERTINENT, "1 notation en échec, 2 articles reportés faute de temps"))

        r = resultat.determiner(collecte(2), bilan({"noté": 2}, 0, (), regroupement="délai dépassé"))
        self.assertEqual((r.valeur, r.detail), (RIEN_DE_PERTINENT, "regroupement en échec"))

    def test_degrade(self):
        for c, e, detail in (
                (collecte(50), bilan({"noté": 48, "échec de contenu": 2}), "2 notations en échec"),
                (collecte(), bilan({"noté": 1}, regroupement="coupé"), "regroupement en échec"),
                (collecte(), bilan({"noté": 1}, lots=["échec de contenu"]), "1 lot de synthèse incomplet ou en échec"),
                (collecte(), bilan({"noté": 1}, lots=["échec du service", "partiel", "complet"]),
                 "2 lots de synthèse incomplets ou en échec"),
                (collecte(reportes=4), bilan({"noté": 1, "reporté": 1}), "5 articles reportés"),
                (collecte(erreurs=30), bilan({"noté": 1}), "30 sources en erreur sur 42")):
            with self.subTest(detail):
                r = resultat.determiner(c, e)
                self.assertEqual((r.valeur, r.cause, r.detail), (DEGRADE, "", detail))

    def test_publie(self):
        for c in (collecte(), collecte(erreurs=21), collecte(reportes=4)):
            r = resultat.determiner(c, bilan({"noté": 1, "exclu": 1}))
            self.assertEqual((r.valeur, r.detail), (PUBLIE, ""))
