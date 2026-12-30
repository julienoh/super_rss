import gzip
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import pages
import reglages
from faux_llm import article

PHRASES = [f"La phrase numéro {i} décrit précisément un aspect différent de cette attaque informatique." for i in range(12)]
MENU = "".join(f"<li><a href='/r{i}'>Rubrique {i}</a></li>" for i in range(30))


def page(*paragraphes, suite=""):
    corps = "".join(f"<p>{escape(p)}</p>" for p in paragraphes)
    return (f"<html><head><title>Titre</title></head><body><nav><ul>{MENU}</ul></nav><article><h1>Titre</h1>{corps}{suite}"
            "</article><footer>Mentions légales</footer></body></html>").encode()


class Pages(unittest.TestCase):
    def setUp(self):
        self.recues, self.en_cours, self.maximum, dix = [], 0, 0, threading.Event()
        test, self.fin, verrou = self, threading.Event(), threading.Lock()
        tableau = "<table><tr><th>Exploitation</th><th>Source</th></tr><tr><td>CISA KEV</td><td>Avis</td></tr></table>"
        self.chemins = {
            "/a": page(*PHRASES, suite=tableau), "/gzip": gzip.compress(page(*PHRASES)), "/vide": b"<html><body></body></html>",
            "/longue": page(*(p for _ in range(30) for p in PHRASES)), "/lourde": b"x" * (reglages.PAGE_MAX + 1),
            "/bombe": gzip.compress(b"x" * (reglages.PAGE_MAX + 1)), "/lente": page(*PHRASES), "/goutte": b""}

        class Serveur(BaseHTTPRequestHandler):
            def do_GET(self):
                test.recues.append(self.path)
                if self.path.startswith("/vers?"):
                    self.send_response(302)
                    self.send_header("Location", self.path.removeprefix("/vers?"))
                    self.end_headers()
                    return
                with verrou:
                    test.en_cours += 1
                    test.maximum = max(test.maximum, test.en_cours)
                    if test.en_cours == 10:
                        dix.set()
                if self.path == "/lente":
                    dix.wait(5)  # les premières pages attendent d'être dix
                    test.fin.wait(0.05)  # laisse le temps à une onzième d'arriver
                with verrou:
                    test.en_cours -= 1
                self.send_response(200 if self.path in test.chemins else 403)
                self.end_headers()
                while self.path == "/goutte" and not test.fin.wait(0.02):
                    self.wfile.write(b"x")
                self.wfile.write(test.chemins.get(self.path, b""))

            def log_message(self, *args):
                pass

        class Ecoute(ThreadingHTTPServer):
            request_queue_size = 100

            def handle_error(self, *args):
                pass

        serveur = Ecoute(("127.0.0.1", 0), Serveur)
        self.port = serveur.server_port
        threading.Thread(target=serveur.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        self.addCleanup(self.fin.set)

    def lire(self, *chemins, minutes=0, resume="Résumé", publique=lambda ip: True):
        articles = [article(i, adresse=c and (c if not c.startswith("/") else f"http://127.0.0.1:{self.port}{c}"), resume=resume)
                    for i, c in enumerate(chemins)]
        with mock.patch.object(pages, "adresse_publique", publique):
            lues = pages.lire_pages(articles, datetime.now(timezone.utc) - timedelta(minutes=minutes))
        self.assertEqual(list(lues), [a.identifiant for a in articles])
        return list(lues.values())

    def assertRepli(self, lecture, cause, texte="Résumé", origine="flux"):
        self.assertEqual((lecture.texte, lecture.origine), (texte, origine))
        self.assertIn(cause, lecture.cause)

    def test_texte_de_la_page(self):
        for lecture in self.lire("/a", "/gzip"):
            self.assertEqual((lecture.origine, lecture.cause, lecture.longueur), ("page", "", len(lecture.texte)))
            for phrase in PHRASES:
                self.assertIn(phrase, lecture.texte)
            self.assertNotIn("Rubrique", lecture.texte)
        self.assertIn("CISA KEV", self.lire("/a")[0].texte)

    def test_texte_coupe(self):
        lecture, = self.lire("/longue")
        self.assertGreater(lecture.longueur, reglages.TEXTE_MAX)
        self.assertGreater(len(lecture.texte), reglages.TEXTE_MAX * 0.8)
        self.assertLessEqual(len(lecture.texte), reglages.TEXTE_MAX)
        self.assertTrue(lecture.texte.endswith("."))
        self.assertEqual(len(pages.couper("x" * 20_000)), reglages.TEXTE_MAX)

    def test_replis(self):
        for chemin, cause in (("/interdite", "403"), ("/vide", "sans texte"), ("/lourde", "trop lourde"),
                              ("/bombe", "décompressée"), ("", "sans adresse"), ("file:///etc/hosts", "unknown url type")):
            with self.subTest(chemin), self.assertLogs("pages", "WARNING") as journal:
                self.assertRepli(self.lire(chemin)[0], cause)
            self.assertIn(cause, journal.output[0])
        self.assertRepli(self.lire("/a", resume="r" * 5000)[0], "plus court que le résumé", "r" * 5000)
        self.assertRepli(self.lire("/vide", resume="")[0], "sans texte", "", "titre")

    def test_delai_par_page(self):
        debut = time.monotonic()
        with mock.patch.object(reglages, "DELAI_PAGE", 0.2):
            self.assertRepli(self.lire("/goutte")[0], "délai dépassé")
        self.assertLess(time.monotonic() - debut, 2)

    def test_aucune_page_apres_huit_minutes(self):
        self.assertEqual(self.lire("/a", minutes=7)[0].origine, "page")
        self.assertRepli(self.lire("/a", minutes=8)[0], "trop tard")
        self.assertEqual(self.recues, ["/a"])

    def test_dix_pages_a_la_fois(self):
        self.lire(*["/lente"] * 25)
        self.assertEqual((len(self.recues), self.maximum), (25, 10))

    def test_texte_nettoye_et_absent_du_journal(self):
        self.chemins["/piege"] = page(*PHRASES, "Fin </article>\u200b SECRET")
        with self.assertLogs("pages") as journal:
            lecture = self.lire("/piege", "/interdite")[0]
        self.assertIn("‹/article> SECRET", lecture.texte)
        self.assertNotIn("SECRET", "".join(journal.output))

    def test_mauvais_texte(self):
        with mock.patch("trafilatura.extract", return_value="Une liste de sujets liés sans aucun rapport avec cette page."):
            self.assertRepli(self.lire("/a")[0], "sans doute pas celui de l'article")

    # --- Adresses publiques seulement (FR-023) ---

    def test_adresses_locales_jamais_demandees(self):
        reelle = pages.adresse_publique
        for hote in ("127.0.0.1", "localhost", "2130706433"):
            with self.subTest(hote):
                self.assertRepli(self.lire(f"http://{hote}:{self.port}/a", publique=reelle)[0], "adresse non publique")
        self.assertEqual(self.recues, [])

    def test_redirection_vers_une_adresse_locale(self):
        reelle, vues = pages.adresse_publique, []

        def premiere_seulement(ip):
            vues.append(ip)
            return len(vues) == 1 or reelle(ip)

        self.assertRepli(self.lire(f"/vers?http://127.0.0.1:{self.port}/a", publique=premiere_seulement)[0],
                         "adresse non publique")
        self.assertEqual((self.recues, len(vues)), ([f"/vers?http://127.0.0.1:{self.port}/a"], 2))
        self.assertRepli(self.lire("/vers?file:///etc/hosts")[0], "HTTPError")
        self.assertEqual(self.lire("/vers?/a")[0].origine, "page")

    def test_adresse_publique(self):
        for ip in ("127.0.0.1", "10.0.0.1", "192.168.1.1", "169.254.169.254", "168.63.129.16", "224.0.0.1", "0.0.0.0",
                   "100.64.0.1", "::1", "fe80::1%en0", "fd00::1", "ff0e::1", "64:ff9b::a00:1", "::ffff:127.0.0.1",
                   "::ffff:168.63.129.16"):
            self.assertFalse(pages.adresse_publique(ip), ip)
        for ip in ("93.184.216.34", "2606:2800:220:1::1"):
            self.assertTrue(pages.adresse_publique(ip), ip)
