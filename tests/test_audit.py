import logging
import re
import tempfile
import threading
import unittest
from collections import Counter
from datetime import timedelta
from pathlib import Path
from unittest import mock

import audit
import reglages
import sujets
from audit import Bilan, Erreur
from collecte import Collecte, EtatSource, Source
from faux_llm import CLE, article, noter, publie
from flux import MAINTENANT
from llm import Appel
from notation import Notation
from pages import Lecture
from resultat import DEGRADE, ECHEC, PUBLIE, RIEN_DE_PERTINENT, Resultat
from sujets import Evaluation


def appel(role="notation", n=1, prix=0.01, **champs):
    return Appel(role, [f"https://site{n}.org/a"], f"modele/{role}", **({"envoyes": 1000, "cache": 250, "recus": 50, "raisonnement": 20,
                                                                         "prix": prix} | champs))


def collecte(articles=(), reportes=(), bilans=(("Source 1", "correcte", ""),), **comptes):
    return Collecte(list(articles), list(reportes), set(), [EtatSource(Source(n, n), e, erreur, 3, MAINTENANT) for n, e, erreur in bilans],
                    Counter(comptes))


def simple(**champs):
    """Un run publié, sans anomalie, d'un seul article."""
    n = noter(1)
    n.calcul, n.preuve = "sujet_ia +2 mouvement +2 = 4", True
    s = sujets.former([n])
    e = Evaluation([n], [s], lots=[([s], "complet")], durees={"pages": 2, "notation": 61.4})
    return Bilan(**({"debut": MAINTENANT, "planifie": True, "appels": [appel()], "technologies": 3, "collecte": collecte([n.article]),
                     "evaluation": e, "resultat": Resultat(PUBLIE), "duree_collecte": 4.2} | champs))


def composer(bilan):
    return audit.composer_journal(bilan, MAINTENANT + timedelta(minutes=9, seconds=5))[1]


def partie(html, numero):
    """Texte d'une partie, une ligne par `<br>` ou bloc."""
    morceau = re.search(rf"<h2>{numero}\. .*?(?=<h2>{numero + 1}\. |</body>)", html, re.S)[0]
    return re.sub(r"<[^>]+>", "", re.sub(r"<br>|</p>|</h\d>|</summary>", "\n", morceau))


class CaptureErreurs(unittest.TestCase):
    def test_capture(self):
        erreurs = []
        capture = audit.Capture(erreurs, CLE)
        racine = logging.getLogger()
        racine.addHandler(capture)
        self.addCleanup(racine.removeHandler, capture)
        logging.getLogger("llm").error("clé %s refusée", CLE)
        logging.getLogger("pages").warning("repli")
        logging.getLogger("notation").info("exclu")
        logging.getLogger("trafilatura").error("externe")
        self.assertEqual([(e.etape, e.message, e.grave) for e in erreurs], [("llm", "clé [clé] refusée", True), ("pages", "repli", False)])
        self.assertRegex(erreurs[0].heure, r"^\d\d:\d\d:\d\d$")
        fils = [threading.Thread(target=logging.getLogger("notation").warning, args=("x",)) for _ in range(20)]
        for fil in fils:
            fil.start()
        for fil in fils:
            fil.join()
        self.assertEqual(len(erreurs), 22)

    def test_sans_cle(self):
        erreurs = []
        audit.Capture(erreurs, "").handle(logging.makeLogRecord({"name": "run", "msg": "abc", "levelno": logging.ERROR}))
        self.assertEqual(erreurs[0].message, "abc")


class NomEtPrix(unittest.TestCase):
    def test_nom(self):
        nom, html = audit.composer_journal(simple(appels=[appel(prix=0.0301), appel(prix=0.0009)]), MAINTENANT)
        self.assertEqual(nom, "2026-12-30_06h17_0.031-USD.html")
        self.assertIn("<title>Journal du 30/12/2026 à 6h17 (0,031 $)</title>", html)
        self.assertEqual(audit.composer_journal(simple(appels=[]), MAINTENANT)[0], "2026-12-30_06h17_0.000-USD.html")

    def test_prix_manquant(self):
        nom, html = audit.composer_journal(simple(appels=[appel(prix=0.031), appel(n=2, prix=None)]), MAINTENANT)
        self.assertEqual(nom, "2026-12-30_06h17_0.031-USD-prix-partiel.html")
        self.assertIn("(0,031 $, partiel)</title>", html)
        self.assertIn("Coût : 0,031 $, partiel", partie(html, 1))
        self.assertIn("inconnu", partie(audit.composer_journal(simple(appels=[appel(prix=None)]), MAINTENANT)[1], 8))


class ListeEtPurge(unittest.TestCase):
    def test_liste(self):
        runs = [{"date": "2026-12-29T05:17:00+00:00", "resultat": "échec", "notes": 0, "retenus": 0, "prix": 0.5, "partiel": True},
                {"date": "2026-12-30T10:47:00+00:00", "resultat": "publié", "notes": 141, "retenus": 14, "prix": 0.031, "partiel": False,
                 "journal": "2026-12-30_11h47_0.031-USD.html"}]
        html = audit.composer_liste(runs)
        texte = re.sub(r"<[^>]+>", "", html.replace("<br>", "\n").replace("</p>", "\n"))
        self.assertIn("Coût des 30 derniers jours : 0,531 $, partiel\n30/12/2026 à 11h47 · publié\n141 notés, 14 retenus · 0,031 $ · Journal\n"
                      "29/12/2026 à 6h17 · échec\n0 notés, 0 retenus · 0,500 $, partiel · journal absent\n", texte)
        self.assertIn('<a href="https://julienoh.github.io/super_rss/journaux/2026-12-30_11h47_0.031-USD.html">Journal</a>', html)

    def test_purge(self):
        with tempfile.TemporaryDirectory() as dossier:
            for nom in ("2026-11-29_06h17_0.031-USD.html", "2026-11-30_06h17_0.031-USD.html", "2026-12-30_06h17_0.031-USD.html",
                        "index.html", "copie-2026-11-29_06h17_0.031-USD.html"):
                (Path(dossier) / nom).touch()
            audit.purger(Path(dossier), MAINTENANT)
            self.assertEqual(sorted(f.name[:10] for f in Path(dossier).iterdir()), ["2026-11-30", "2026-12-30", "copie-2026", "index.html"])
            audit.purger(Path(dossier) / "absent", MAINTENANT)


class PartiesVisibles(unittest.TestCase):
    def test_entete(self):
        texte = partie(composer(simple()), 1)
        for attendu in ("Début : 30/12/2026 à 6h17", "Durée : 9 min 5 s", "Résultat : publié", "Déclenchement : planifié", "Sujets publiés : 1",
                        "Coût : 0,010 $"):
            self.assertIn(attendu, texte)
        texte = partie(composer(simple(planifie=False, resultat=Resultat(ECHEC, "appels LLM arrêtés", "402 <refus>"))), 1)
        for attendu in ("Résultat : échec, appels LLM arrêtés, 402 &lt;refus&gt;", "à la demande", "Sujets publiés : 0"):
            self.assertIn(attendu, texte)
        self.assertIn("rien de pertinent, regroupement en échec",
                      partie(composer(simple(resultat=Resultat(RIEN_DE_PERTINENT, detail="regroupement en échec"))), 1))

    def test_rien_a_signaler(self):
        self.assertIn("Rien à signaler", partie(composer(simple()), 2))

    def test_a_verifier(self):
        sans, archive = noter(1, essentiel=""), noter(2)
        sans.lecture = Lecture("x" * 6000, "flux", "HTTPError : 403", 24000)
        notations = [sans, archive, Notation(article(3), sans.lecture, "échec du service", "délai"),
                     Notation(article(4), sans.lecture, "reporté", "tard")]
        e = Evaluation(notations, [sujets.former([sans])], [sujets.former([archive])])
        html = composer(simple(
            evaluation=e, appels=[appel(cache=0, coupee=True), appel(n=2, cache=0)], abandonnes=["https://site3.org/a"],
            resultat=Resultat(DEGRADE), erreurs=[Erreur("06:18:01", "sujets", "regroupement <raté>", True), Erreur("06:18:02", "pages", "repli", False)],
            collecte=collecte(reportes=[(article(5), "plafond du run")],
                              bilans=(("A", "défaillante", "500"), ("B", "muette", ""), ("C", "en erreur", "x")))))
        texte = partie(html, 2)
        for attendu in ("Notations en échec : 1", "Articles reportés : 2", "Articles abandonnés : 1", "Sources défaillantes : A", "Sources muettes : B",
                        "Sources en erreur : C", "Textes coupés : 3", "Replis sur le résumé ou le titre : 3", "Réponses coupées : 1",
                        "Phrases de preuve introuvables : 1", "Sujets publiés sans élément stratégique : 1", "Cache jamais utilisé",
                        "06:18:01, sujets : regroupement &lt;raté&gt;", "Avertissements (1)"):
            self.assertIn(attendu, texte)
        self.assertNotIn("Rien à signaler", texte)
        self.assertLess(html.index("regroupement &lt;raté"), html.index("<details><summary>Avertissements"))
        self.assertLess(html.index("<details><summary>Avertissements"), html.index("repli<"))

    def test_articles(self):
        gros = sujets.former([noter(1, 4), noter(2, 4)], publie())
        ancien_seul, ecarte = sujets.former([noter(3, 2)]), sujets.former([noter(4, 5)])
        notations = [*gros.nouveaux, *ancien_seul.nouveaux, *ecarte.nouveaux, Notation(article(5), Lecture("", "page", "", 0), "exclu", "hors périmètre"),
                     Notation(article(6), Lecture("", "page", "", 0), "échec de contenu", "vide")]
        c = collecte([n.article for n in notations], [(article(9), "plafond du run")], récupérés=12, doublons=2, abandonnés=1)
        c.comptes |= Counter({"déjà traités": 3, "mis à jour": 1})
        texte = partie(composer(simple(collecte=c, evaluation=Evaluation(notations, [gros], [ancien_seul], [ecarte]))), 3)
        for attendu in ("Récupérés dans la fenêtre : 12", "Déjà traités : 3", "Mis à jour : 1", "Doublons : 2", "Déjà abandonnés : 1",
                        "Reportés : 1", "Exclus : 1 (hors périmètre : 1)", "Notés : 4", "En échec : 1", "Abandonnés pendant ce run : 0",
                        "Note 5 : 1", "Note 4 : 2", "Note 3 : 0", "Note 2 : 1", "Note 1 : 0", "Articles regroupés : 2",
                        "Sujets relevés par le nombre de sources : 1", "Sujets retenus : 1 (2 articles)", "Sujets écartés par le plafond : 1",
                        "Sujets rapprochés d&#x27;un sujet ancien : 1", "Sujets publiés : 1"):
            self.assertIn(attendu, texte)

    def test_depense(self):
        texte = partie(composer(simple(appels=[appel(erreur="délai", prix=None), appel(), appel(n=2), appel("synthese", prix=0.1)])), 4)
        for attendu in ("notation\nModèle : modele/notation\nAppels : 3, dont 1 nouvelle tentative\nTokens envoyés : 3\u202f000, dont 750 lus dans le cache (25 %)\n"
                        "Tokens reçus : 150, dont 60 de raisonnement\nPrix : 0,020 $, partiel", "synthese\n", "Total\nModèle : modele/notation, modele/synthese\n"
                        "Appels : 4, dont 1 nouvelle tentative", "Prix : 0,120 $, partiel", "Coût moyen par sujet publié : 0,120 $, partiel"):
            self.assertIn(attendu, texte)


class PartiesRepliees(unittest.TestCase):
    def test_textes(self):
        n = noter(1)
        n.lecture = Lecture("x" * 6000, "page", "", 24000)
        repli = noter(2)
        repli.lecture = Lecture("court", "flux", "HTTPError : 403", 5)
        e = Evaluation([n, repli], [sujets.former([n, repli])])
        texte = partie(composer(simple(evaluation=e)), 5)
        for attendu in ("Pages lues : 1", "Limite de longueur : 12\u202f000 caractères", "Textes coupés : 1", "Source 1 : Article 1., 24\u202f000 caractères, 25 % conservés",
                        "Replis : 1", "Source 2 : Article 2., résumé du flux, HTTPError : 403"):
            self.assertIn(attendu, texte)
        with mock.patch.object(reglages, "TEXTE_MAX", 30000):
            texte = partie(composer(simple(evaluation=e)), 5)
        self.assertIn("30\u202f000 caractères", texte)
        self.assertIn("Textes coupés : 0", texte)

    def test_sources_et_durees(self):
        html = composer(simple(collecte=collecte(bilans=(("Source 1", "correcte", ""), ("B", "défaillante", "500")))))
        self.assertIn("Source 1 : correcte, 3 récupérés, 1 retenus\nB : défaillante, 500, 3 récupérés, 0 retenus", partie(html, 6))
        self.assertIn("collecte : 4 s\npages : 2 s\nnotation : 1 min 1 s\ntotal : 9 min 5 s", partie(html, 7))

    def test_detail(self):
        b = simple()
        n = b.evaluation.notations[0]
        n.payant, n.consequence = True, "Une conséquence."
        ramene = noter(2, 4, essentiel="")
        ramene.calcul, ramene.note_origine = "sujet_ia +2 obligation +2 action immediate +2 = 6", 5
        faille, zero = noter(3, 2), noter(4, 1)
        faille.calcul, zero.calcul = "produit (Serveur X)", "= 0"
        suite = sujets.former([ramene], publie())
        lecture = Lecture("", "page", "", 0)
        exclu, echec = Notation(article(5), lecture, "exclu", "hors périmètre"), Notation(article(6), lecture, "échec du service", "délai dépassé")
        b.evaluation = Evaluation([exclu, zero, faille, n, ramene, echec], [*b.evaluation.sujets, suite], [sujets.former([faille]), sujets.former([zero])],
                                  regroupement="réponse coupée", lots=[(b.evaluation.sujets, "partiel")])
        b.collecte.reportes, b.abandonnes = [(article(7), "plafond par source")], [echec.article.identifiant]
        b.appels += [appel("regroupement", erreur="réponse coupée"), appel("synthese", prix=0.02)]
        texte = partie(composer(b), 8)
        for attendu in ("4/5 - Article 1.", "Sujet IA +2, mouvement stratégique +2 = 4 points, note 4", "Article payant", "Élément stratégique : Essentiel",
                        "Conséquence explicite : Une conséquence.", "Faits : Faits", "Phrase de preuve : trouvée", "Texte : page, 4 caractères",
                        "Sujet : Article 1., note 4, 1 source, retenu",
                        "modele/notation, 1\u202f000 tokens envoyés, dont 250 lus dans le cache, 50 reçus, 0,01000 $",
                        "Sujet IA +2, obligation nouvelle +2, action immédiate +2 = 6 points, note 5, ramenée à 4 sans élément stratégique",
                        "suite de « Ancien titre »", "Produit attaqué : Serveur X, note 2", "Aucun critère = 0 point, note 1", "archivé",
                        "exclu : hors périmètre", "échec du service : délai dépassé, article abandonné", "reporté : plafond par source",
                        "Regroupement : réponse coupée", "Lot 1, partiel : Article 1.", "modele/synthese"):
            self.assertIn(attendu, texte)
        ordre = [texte.index(repere) for repere in (*(f"Article {n}." for n in (1, 2, 3, 4)), "Regroupement : ", "Lot 1, ",
                                                    *(f"Article {n}." for n in (5, 6, 7)))]
        self.assertEqual(ordre, sorted(ordre))

    def test_reglages(self):
        texte = partie(composer(simple()), 9)
        for attendu in ("Version du code : ", "Noms de technologies suivies : 3", "NOTE_MIN : 4", "TEXTE_MAX : 12000", "budget_raisonnement", "sujet_ia"):
            self.assertIn(attendu, texte)


class RunIncomplet(unittest.TestCase):
    def test_avant_la_collecte(self):
        html = composer(Bilan(MAINTENANT, False, [], resultat=Resultat(ECHEC, "fichier de sources illisible")))
        for n in (3, 5, 6, 8):
            self.assertIn("Sans objet : le run s'est arrêté avant cette étape", partie(html, n).replace("&#x27;", "'"))
        self.assertIn("Appels : 0", partie(html, 4))
        self.assertIn("Noms de technologies suivies : inconnu", partie(html, 9))

    def test_pendant_l_evaluation(self):
        html = composer(simple(evaluation=None, resultat=Resultat(ECHEC, "erreur interne"), collecte=collecte(récupérés=7)))
        self.assertIn("Récupérés dans la fenêtre : 7", partie(html, 3))
        self.assertIn("Appels : 1", partie(html, 4))
        self.assertIn("modele/notation", partie(html, 8))


class Surete(unittest.TestCase):
    def test_structure(self):
        html = composer(simple())
        self.assertTrue(html.startswith('<!DOCTYPE html>\n<html lang="fr">'))
        for page in (html, audit.composer_liste([])):
            self.assertIn('<meta name="robots" content="noindex">', page)
            self.assertIn('<meta name="viewport" content="width=device-width', page)
            self.assertIn("overflow-wrap: anywhere", page)
            self.assertNotRegex(page, r"<script|<link|<img|<iframe|@import|url\(|src=")
        self.assertEqual(re.findall(r"(<summary>)?<h2>(\d)\.", html), [("" if n < 5 else "<summary>", str(n)) for n in range(1, 10)])

    def test_textes_neutralises(self):
        piege = '<script>alert("x")</script>'
        n = noter(1, titre=piege, source=piege, essentiel=piege, consequence=piege, faits=piege, adresse="javascript:alert(1)")
        n.calcul, n.lecture = f"produit ({piege})", Lecture("SECRETE", "flux", piege, 50000)
        s = sujets.former([n], publie(titre=piege))
        with self.assertLogs("publication", "WARNING"):
            html = composer(simple(
                evaluation=Evaluation([n], [s], regroupement=piege, lots=[([s], piege)]), erreurs=[Erreur("06:18:01", "llm", piege, True)],
                resultat=Resultat(DEGRADE, detail=piege), appels=[appel(erreur=piege)],
                collecte=collecte(reportes=[(article(2, titre=piege), piege)], bilans=((piege, "défaillante", piege),))))
        self.assertNotIn("<script", html)
        self.assertNotIn('href="javascript', html)
        self.assertNotIn("SECRETE", html)
