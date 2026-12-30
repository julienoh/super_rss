import copy
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import feedparser

import etat
import publication
import resultat
import sujets
from collecte import Collecte, EtatSource, Source
from faux_llm import CLE, AvecLLM, article, erreur, fiche, lire, noter, publie
from flux import MAINTENANT, il_y_a
from resultat import DEGRADE, ECHEC, PUBLIE, RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT, Resultat

LISTE = '<a href="https://julienoh.github.io/super_rss/">Tous les journaux</a>'


def sujet(*notations, ancien=None, texte="Texte.", **champs):
    s = sujets.former(list(notations) or [noter(1)], ancien)
    s.titre, s.texte = champs.pop("titre", "Titre"), texte
    for nom, valeur in champs.items():
        setattr(s, nom, valeur)
    return s


def collecte(*bilans):
    """`bilans` : (nom, état, erreur)."""
    return Collecte([], [], set(), [EtatSource(Source(n, n), e, erreur, 0, MAINTENANT) for n, e, erreur in bilans], Counter())


def bulletin(*formes, r=Resultat(PUBLIE), c=collecte(), journal=None):
    return publication.composer_bulletin(list(formes), r, c, MAINTENANT, journal)


class Entrees(unittest.TestCase):
    def test_entree(self):
        self.assertEqual(bulletin(sujet(explicite="E", deduite="D")), (
            "<details><summary><strong>4/5 - Titre</strong></summary><p>Texte.</p><p>Conséquence explicite : E</p>"
            '<p>Conséquence déduite IA : D</p><p><a href="https://site1.org/a">Source 1</a></p></details>' f"<p>{LISTE}</p>"))

    def test_parties_absentes(self):
        self.assertNotIn("explicite", bulletin(sujet(deduite="D")))
        self.assertIn('<strong>4/5 - Article 1.</strong></summary><p><a href="https://site1.org/a">Source 1</a></p></details>',
                      bulletin(sujets.former([noter(1)])))

    def test_article_sans_titre(self):
        n = noter(1, source="Next.ink")
        n.article.titre = ""
        self.assertIn('<strong>4/5 - Article de Next.ink</strong></summary><p><a href="https://site1.org/a">Next.ink</a></p></details>',
                      bulletin(sujets.former([n])))

    def test_textes_neutralises(self):
        piege = '<script>"x"</script>\n&\u200b'
        neutre = "&lt;script&gt;&quot;x&quot;&lt;/script&gt; &amp;"
        html = bulletin(sujet(noter(1, source=piege, adresse='https://x.org/?a=1&b="><script>'), titre=piege, texte=piege,
                              explicite=piege, deduite=piege))
        self.assertEqual(html.count(neutre), 5)
        self.assertIn('href="https://x.org/?a=1&amp;b=&quot;&gt;&lt;script&gt;"', html)
        self.assertNotIn("<script", html)
        self.assertNotIn("\n", html)

    def test_adresse_inactive(self):
        for adresse in ("javascript:alert(1)", "file:///etc/hosts", "data:text/html,x"):
            with self.subTest(adresse), self.assertLogs("publication", "WARNING"):
                self.assertIn("<p>Source 1</p>", bulletin(sujet(noter(1, adresse=adresse))))
        self.assertIn("<p>Source 1</p>", bulletin(sujet(noter(1, adresse=""))))

    def test_nombre_et_notes(self):
        html = bulletin(sujet(noter(1, 4, source="ZDNet France"), noter(2, 5, source="Next.ink"), noter(3, 4, source="C")))
        self.assertIn("<strong>5/5 - Titre (3)</strong>", html)
        self.assertIn('<p>5/5 <a href="https://site2.org/a">Next.ink</a> · 4/5 <a href="https://site1.org/a">ZDNet France</a> · '
                      '4/5 <a href="https://site3.org/a">C</a></p>', html)
        html = bulletin(sujet(*(noter(n, 2) for n in range(4))))
        self.assertEqual((html.count("4/5"), html.count("2/5")), (1, 4))

    def test_deja_paru(self):
        ancien = publie(jours=11, articles=[90])
        ancien["articles"] |= publie(jours=10, articles=[91])["articles"]
        ancien["articles"]["https://site91.org/a"]["payant"] = True
        html = bulletin(sujet(noter(1), ancien=ancien))
        self.assertIn("<strong>4/5 - Titre (3*)</strong>", html)
        self.assertIn('<p>4/5 <a href="https://site1.org/a">Source 1</a><br>Déjà paru : 4/5 <a href="https://site91.org/a">Source 91</a> '
                      '(payant) (20/12) · 4/5 <a href="https://site90.org/a">Source 90</a> (19/12)</p>', html)

    def test_payant(self):
        n = noter(1)
        n.payant = True
        self.assertIn("Source 1</a> (payant)</p>", bulletin(sujet(n)))

    def test_ordre(self):
        hier = il_y_a(hours=7)  # le 29 à 23 h 17, heure de Paris
        formes = {
            "sans stratégie": sujet(noter(1, 4, essentiel="")),
            "hier 4": sujet(noter(2, 4, date=hier)), "hier 5": sujet(noter(3, 5, date=hier)),
            "4": sujet(noter(4, 4)), "4 suivi": sujet(noter(5, 4), ancien=publie()),
            "4 sans date": sujet(noter(6, 4, date=None), noter(7, 2, date=None), noter(8, 2, date=None), noter(9, 2, date=None), note=4),
            "5": sujet(noter(10, 5), texte=""), "ce matin": sujet(noter(11, 3, date=il_y_a(hours=6)), note=3)}
        for titre, s in formes.items():
            s.titre = f"[{titre}]"
        html = bulletin(*formes.values())
        self.assertEqual(sorted(formes, key=lambda t: html.index(f"[{t}]")),
                         ["5", "4 sans date", "4 suivi", "4", "ce matin", "hier 5", "hier 4", "sans stratégie"])
        for n in range(1, 12):
            self.assertIn(f"https://site{n}.org/a", html)


class Pied(unittest.TestCase):
    def test_sources_a_verifier(self):
        bilans = [("A", "défaillante", "délai <15 s>"), ("B", "muette", ""), ("C", "en erreur", "500"),
                  *((f"S{n}", "correcte", "") for n in range(5))]
        self.assertIn("<p>Sources à vérifier :<br>A : défaillante, délai &lt;15 s&gt;<br>B : muette</p><p><a", bulletin(c=collecte(*bilans)))
        self.assertIn("A : défaillante, délai &lt;15 s&gt;<br>B : muette<br>C : en erreur, 500</p>", bulletin(c=collecte(*bilans[:3])))

    def test_run_degrade(self):
        self.assertIn("</details><p>Run dégradé : 2 notations en échec</p><p><a",
                      bulletin(sujet(), r=Resultat(DEGRADE, detail="2 notations en échec")))

    def test_liens_des_journaux(self):
        self.assertTrue(bulletin(sujet(), journal=("https://j.org/1", "0,031 $")).endswith(
            f'</details><p><a href="https://j.org/1">Journal du 30/12/2026 (0,031 $)</a> · {LISTE}</p>'))


class AvecFlux(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.chemin = Path(dossier.name) / "site" / "feed.xml"
        self.etat = {}

    def run_(self, valeur, jours=0, heures=0, html="", **champs):
        """Un run `jours` après le 30/12 à 6 h 17 ; renvoie les éléments du flux."""
        self.moment = MAINTENANT + timedelta(days=jours, hours=heures)
        publication.suivre(self.etat, Resultat(valeur, **champs), self.moment, html, f"https://runs.org/{jours}")
        return self.elements()

    def elements(self):
        publication.ecrire_flux(self.etat, self.chemin, getattr(self, "moment", MAINTENANT))
        lu = feedparser.parse(io.BytesIO(self.chemin.read_bytes()))
        self.assertEqual((lu.bozo, lu.version), (False, "rss20"))
        return lu.entries

    def alerte(self, *arguments, **champs):
        """Texte de la seule alerte du flux, ou vide."""
        alertes = [e for e in self.run_(*arguments, **champs) if e.title.startswith("⚠")]
        self.assertLessEqual(len(alertes), 1)
        for a in alertes:
            self.assertLessEqual(datetime(*a.published_parsed[:6], tzinfo=timezone.utc), self.moment)
        return f"{alertes[0].title} | {alertes[0].summary.replace('<br />', '<br>')}" if alertes else ""


class Flux(AvecFlux):
    def test_vide_puis_bulletin(self):
        self.assertEqual(self.elements(), [])
        html = bulletin(sujet())
        e, = self.run_(PUBLIE, heures=5.5, html=html)
        self.assertEqual((e.title, e.id, e.published), (
            "Digest du 30/12/2026 à 11h47", "https://julienoh.github.io/super_rss/feed.xml#bulletin-20261230-1047",
            "Wed, 30 Dec 2026 10:47:00 +0000"))
        canal = ET.parse(self.chemin).getroot().find("channel")
        self.assertEqual(canal.findtext("item/description"), html)
        self.assertEqual(canal.find("item/guid").get("isPermaLink"), "false")
        self.assertEqual([canal.findtext(b) for b in ("link", "language", "lastBuildDate")],
                         ["https://julienoh.github.io/super_rss/", "fr", "Wed, 30 Dec 2026 10:47:00 +0000"])
        self.assertEqual(canal.find("{http://www.w3.org/2005/Atom}link").attrib, {
            "href": "https://julienoh.github.io/super_rss/feed.xml", "rel": "self", "type": "application/rss+xml"})

    def test_caracteres_interdits(self):
        e, = self.run_(PUBLIE, html="<p>a\x0bb\ufffec\uffffd\ud800é😀</p>")
        self.assertEqual(e.summary, "<p>abcdé😀</p>")

    def test_ecriture_interrompue(self):
        self.run_(PUBLIE, html="<p>Ancien</p>")
        avant = self.chemin.read_bytes()
        with mock.patch("publication.os.replace", side_effect=OSError), self.assertRaises(OSError):
            self.run_(PUBLIE, html="<p>Neuf</p>")
        self.assertEqual(self.chemin.read_bytes(), avant)

    def test_bulletin_conserve_ou_remplace(self):
        self.run_(PUBLIE, html="<p>Un</p>")
        for valeur in (RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT, ECHEC):
            avant = copy.deepcopy(self.etat["bulletin"])
            self.run_(valeur, 1, cause="erreur interne" if valeur == ECHEC else "")
            self.assertEqual(self.etat["bulletin"], avant)
        self.assertEqual([e.summary for e in self.run_(DEGRADE, 2, html="<p>Deux</p>")], ["<p>Deux</p>"])

    def test_runs_de_trente_jours(self):
        for jours in (0, 1, 31):
            self.run_(PUBLIE, jours, html="<p>x</p>")
        self.assertEqual(self.etat["runs"], [{"date": "2026-12-31T05:17:00+00:00", "resultat": "publié"},
                                             {"date": "2027-01-30T05:17:00+00:00", "resultat": "publié"}])


class Panne(AvecFlux):
    def test_trois_echecs_puis_reprise(self):
        self.run_(PUBLIE, html="<p>Bulletin</p>")
        vues = []
        with self.assertLogs("publication", "ERROR") as journal:
            for jours in (1, 2, 3):
                alerte, ancien = self.run_(ECHEC, jours, cause="appels LLM arrêtés", detail="402 <refus>")
                self.assertEqual(ancien.summary, "<p>Bulletin</p>")
                vues.append((alerte.title, alerte.id, alerte.published))
        self.assertEqual(len(journal.output), 1)
        self.assertEqual(set(vues), {("⚠ Veille en panne depuis le 31/12 : appels LLM arrêtés",
                                      "https://julienoh.github.io/super_rss/feed.xml#panne-20261231-0517", "Thu, 31 Dec 2026 05:17:00 +0000")})
        self.assertEqual(alerte.summary, (
            "<p>Début : 31/12/2026 à 6h17</p><p>Cause initiale : appels LLM arrêtés</p><p>Détail : 402 &lt;refus&gt;</p>"
            "<p>Runs en échec : 3</p><p>Action attendue : vérifier la clé, les crédits et les modèles réglés</p>"
            f'<p><a href="https://runs.org/3">Dernier run en échec</a> · {LISTE}</p>'))
        with self.assertLogs("publication", "INFO") as journal:
            self.assertEqual(len(self.run_(RIEN_DE_PERTINENT, 4)), 1)
        self.assertIn("3 jours", journal.output[0])
        self.assertNotIn("panne", self.etat)

    def test_cause_qui_change(self):
        self.run_(ECHEC, cause="toutes les sources en erreur")
        self.assertEqual(len(self.elements()), 1)
        alerte = self.alerte(ECHEC, 1, cause="fichier de sources illisible")
        self.assertTrue(alerte.startswith("⚠ Veille en panne depuis le 30/12 : toutes les sources en erreur |"))
        self.assertIn("<p>Dernière cause : fichier de sources illisible</p><p>Runs en échec : 2</p>"
                      "<p>Action attendue : corriger sources.opml</p>", alerte)


class Silence(AvecFlux):
    def test_deux_journees(self):
        self.run_(PUBLIE, html="<p>x</p>")
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU, 1), "")
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU, 1, 5), "")
        self.assertEqual(self.alerte(RIEN_DE_PERTINENT, 2), (
            "⚠ Aucun bulletin depuis 2 jours | <p>Dernier bulletin : 30/12/2026</p><p>Derniers runs :<br>01/01 à 6h17 : rien de pertinent"
            "<br>31/12 à 11h17 : rien de nouveau<br>31/12 à 6h17 : rien de nouveau<br>30/12 à 6h17 : publié</p>" f"<p>{LISTE}</p>"))
        premier = self.elements()[0]
        self.assertEqual(premier.id, "https://julienoh.github.io/super_rss/feed.xml#silence-20261230")
        self.assertIn("depuis 3 jours", self.alerte(RIEN_DE_PERTINENT, 3))
        self.assertEqual((self.elements()[0].id, self.elements()[0].published), (premier.id, premier.published))
        self.assertEqual(self.alerte(PUBLIE, 4, html="<p>y</p>"), "")

    def test_journee_de_six_heures(self):
        self.run_(PUBLIE, html="<p>x</p>")
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU, 2, -3), "")  # le 1er à 3 h 17 : encore la journée du 31
        self.assertIn("depuis 2 jours", self.alerte(RIEN_DE_NOUVEAU, 2))
        # Nuit du passage à l'heure d'été : 6 h 17 n'est que 5 h 17 après minuit.
        self.assertEqual(publication.journee(datetime(2027, 3, 28, 4, 17, tzinfo=timezone.utc)).isoformat(), "2027-03-28")

    def test_journee_sans_run(self):
        self.run_(PUBLIE, html="<p>x</p>")
        self.assertIn("depuis 4 jours", self.alerte(RIEN_DE_NOUVEAU, 4))

    def test_echec_interrompt(self):
        self.run_(PUBLIE, html="<p>x</p>")
        self.run_(ECHEC, 2, cause="erreur interne")
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU, 2, 2), "")
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU, 3), "")
        # L'échec retarde l'alerte, mais elle compte depuis le dernier bulletin.
        self.assertIn("depuis 4 jours | <p>Dernier bulletin : 30/12/2026</p>", self.alerte(RIEN_DE_NOUVEAU, 4))
        self.assertTrue(self.elements()[0].id.endswith("#silence-20270101"))

    def test_depuis_le_premier_run(self):
        self.assertEqual(self.alerte(RIEN_DE_NOUVEAU), "")
        self.assertIn("2 jours | <p>Dernier bulletin : aucun bulletin encore publié</p>", self.alerte(RIEN_DE_NOUVEAU, 1))


class BoutEnBout(AvecLLM):
    def lancer(self, memoire, articles, maintenant):
        """L'enchaînement de contracts/publication.md."""
        e = sujets.evaluer(articles, memoire, ["SUIVIE"], self.appels(), maintenant, lire)
        c = Collecte(articles, [], {a.identifiant for a in articles}, [EtatSource(Source("S", "s"), "correcte", "", 1, maintenant)],
                     Counter())
        r = resultat.determiner(c, e)
        html = ""
        if r.valeur in (PUBLIE, DEGRADE):
            html = publication.composer_bulletin(e.sujets, r, c, maintenant)
            sujets.memoriser(memoire, e.sujets, maintenant)
        publication.suivre(memoire, r, maintenant, html)
        etat.cloturer(memoire, c, e.traites, e.echecs, r.valeur == ECHEC, maintenant)
        publication.ecrire_flux(memoire, self.dossier / "feed.xml", maintenant)
        etat.enregistrer(memoire, self.dossier / "etat.json")
        return r.valeur, (self.dossier / "feed.xml").read_text(encoding="utf-8")

    def test_deux_runs(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = Path(dossier.name)
        self.regles["notation"] = fiche(produit="SUIVIE", passage="PREUVE absente de ce texte")
        valeur, flux = self.lancer({}, [article(1)], MAINTENANT)
        self.assertEqual(valeur, PUBLIE)
        self.regles["regroupement"] = "1, P1"
        valeur, flux = self.lancer(etat.charger(self.dossier / "etat.json"), [article(2)], MAINTENANT + timedelta(days=1))
        self.assertEqual(valeur, PUBLIE)
        self.assertIn("(2*)", flux)
        self.assertIn("Déjà paru : 5/5", flux)
        for interdit in (CLE, "SUIVIE", "PAGE", "PREUVE"):
            self.assertNotIn(interdit, flux + (self.dossier / "etat.json").read_text(encoding="utf-8"))
        self.regles["notation"] = erreur(402)
        valeur, flux = self.lancer(etat.charger(self.dossier / "etat.json"), [article(3)], MAINTENANT + timedelta(days=2))
        self.assertEqual(valeur, ECHEC)
        self.assertIn("Veille en panne", flux)
        self.assertIn("(2*)", flux)
