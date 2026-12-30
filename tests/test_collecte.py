import gzip
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import collecte
from collecte import Source, SourcesIllisibles
from flux import MAINTENANT, article, il_y_a, reponses, rss, sources


def titres(resultat):
    return [a.titre for a in resultat.articles]


def etat_apres(resultat):
    """L'état après un run réussi où tous les articles transmis ont été traités."""
    return {"traites": {a.identifiant: {"vu": "2026-12-29", "empreinte": collecte.empreinte(a.titre, a.resume)}
                        for a in resultat.articles}}


class LireSources(unittest.TestCase):
    def lire(self, corps, entete=""):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "sources.opml"
            chemin.write_text(f'{entete}<opml version="2.0"><body>{corps}</body></opml>', encoding="utf-8")
            return collecte.lire_sources(chemin)

    def test_noms_adresses_ordre_et_dossiers(self):
        lues = self.lire('<outline title="B" text="autre" xmlUrl="https://b.org"/>'
                         '<outline text="Dossier"><outline text=" A  a " xmlUrl="https://a.org"/></outline>')
        self.assertEqual(lues, [Source("B", "https://b.org"), Source("A a", "https://a.org")])

    def test_sources_mal_saisies(self):
        lues = self.lire('<outline text="A" xmlUrl="https://a.org"/><outline xmlUrl="https://sans-nom.org"/>'
                         '<outline text="A" xmlUrl="https://b.org"/><outline text="C" xmlUrl="https://a.org"/>')
        self.assertEqual([s.nom for s in lues], ["A", "https://sans-nom.org", "A", "C"])
        self.assertEqual([bool(s.defaut) for s in lues], [False, True, True, True])

    def test_fichier_illisible(self):
        for corps in ("", '<outline xmlUrl="https://sans-nom.org"/>', "<outline"):
            with self.subTest(corps), self.assertRaisesRegex(SourcesIllisibles, "sources.opml : ."):
                self.lire(corps)
        for encodage in ("inconnu", "shift_jis"):  # inconnu de Python, puis non géré par l'analyseur XML
            with self.subTest(encodage), self.assertRaisesRegex(SourcesIllisibles, "sources.opml : .*encoding"):
                self.lire('<outline text="A" xmlUrl="https://a.org"/>', f'<?xml version="1.0" encoding="{encodage}"?>')
        # Le message paraît dans le flux public : il ne montre pas le chemin.
        with self.assertRaisesRegex(SourcesIllisibles, "^absent.opml : [^/]+$"):
            collecte.lire_sources("/dossier/prive/absent.opml")


class Telecharger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fin = cls.fin = threading.Event()

        class Serveur(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/muet":
                    fin.wait(10)
                    return
                self.send_response(403 if self.path == "/refus" else 200)
                self.end_headers()
                if self.path == "/goutte":
                    while not fin.wait(0.02):
                        self.wfile.write(b"x")
                self.wfile.write({"/simple": b"flux", "/gzip": gzip.compress(b"flux")}.get(self.path, b""))

            def log_message(self, *args):
                pass

        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), Serveur)
        cls.serveur.handle_error = lambda *args: None  # le client abandonne exprès certaines lectures
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.fin.set()
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def lire(self, chemin, delai=5):
        return collecte.telecharger(f"http://127.0.0.1:{self.serveur.server_port}{chemin}", delai)

    def test_contenu(self):
        self.assertEqual(self.lire("/simple"), (b"flux", ""))
        self.assertEqual(self.lire("/gzip"), (b"flux", ""))

    def test_erreurs(self):
        for chemin, cause in (("/refus", "403"), ("/vide", "réponse vide")):
            with self.subTest(chemin):
                contenu, erreur = self.lire(chemin)
                self.assertEqual(contenu, b"")
                self.assertIn(cause, erreur)
        self.assertTrue(collecte.telecharger("pas une adresse", 1)[1])

    def test_delai_total(self):
        for chemin in ("/muet", "/goutte"):
            with self.subTest(chemin):
                debut = time.monotonic()
                self.assertEqual(self.lire(chemin, 0.2), (b"", "délai dépassé (0.2 s)"))
                self.assertLess(time.monotonic() - debut, 3)


class Identifier(unittest.TestCase):
    def test_adresse_normalisee(self):
        attendu = "https://exemple.org/A?id=2&b=%C3%A9&a="
        for adresse in ("https://exemple.org/A?id=2&b=%C3%A9&a=", "http://EXEMPLE.org/A?id=2&b=%C3%A9&a=#xtor=RSS-1",
                        "https://exemple.org/A?utm_source=rss&id=2&fbclid=x&b=%C3%A9&UTM_Medium=y&a=&gclid&mc_cid=1&mc_eid=2&xtor=3"):
            with self.subTest(adresse):
                self.assertEqual(collecte.identifier(adresse, "Titre"), attendu)

    def test_titre_a_defaut_d_adresse(self):
        self.assertEqual(collecte.identifier("", "Titre"), "titre:Titre")


class Texte(unittest.TestCase):
    def test_balises_et_espaces(self):
        self.assertEqual(collecte.texte("<p>Un<!-- > --> <b>mot</b>\n&amp; 5 < 6 et 7 > 3</p>"), "Un mot & 5 < 6 et 7 > 3")

    def test_balises_jamais_fermees(self):  # des minutes de calcul si le temps croît comme le carré de la taille
        self.assertEqual(collecte.texte("<!--" * 200_000), "")
        self.assertEqual(collecte.texte("<a" * 200_000), "<a" * 200_000)


class Collecter(unittest.TestCase):
    def collecter(self, etat=None, attentes=None, **flux):
        return collecte.collecter(sources(*flux), etat or {}, MAINTENANT, reponses(attentes, **flux))

    def test_articles_de_la_fenetre_avec_leur_source(self):
        r = self.collecter(a=rss(article("Récent", "https://e.org/1?utm_source=rss"),
                                 article("Ancien", "https://e.org/2", il_y_a(hours=73))),
                           b=rss(article("Limite", "https://e.org/3", il_y_a(hours=72))))
        self.assertEqual([(a.titre, a.source, a.adresse) for a in r.articles],
                         [("Récent", "a", "https://e.org/1?utm_source=rss"), ("Limite", "b", "https://e.org/3")])
        self.assertEqual(r.vus, {"https://e.org/1", "https://e.org/2", "https://e.org/3"})
        self.assertEqual(r.comptes, {"récupérés": 2})

    def test_seconde_collecte_ne_renvoie_que_les_ajouts(self):
        etat = etat_apres(self.collecter(a=rss(article("A", "https://e.org/1"))))
        avant = repr(etat)
        r = self.collecter(etat, a=rss(article("A", "http://e.org/1?utm_source=rss"), article("B", "https://e.org/2")))
        self.assertEqual(titres(r), ["B"])
        self.assertEqual(r.comptes, {"récupérés": 2, "déjà traités": 1})
        self.assertEqual(repr(etat), avant)

    def test_article_present_dans_deux_flux(self):
        r = self.collecter(a=rss(article("A")), b=rss(article("B")))
        self.assertEqual([(a.titre, a.source) for a in r.articles], [("A", "a")])
        self.assertEqual(r.comptes["doublons"], 1)

    def test_ordre_des_reponses_sans_effet(self):
        flux = {nom: rss(article(nom, f"https://e.org/{nom}"), article("commun", "https://e.org/x")) for nom in "abc"}
        directe = self.collecter(**flux)
        self.assertEqual(titres(directe), ["a", "commun", "b", "c"])  # à date égale : ordre du fichier, puis du flux
        self.assertEqual(self.collecter(attentes={"a": 0.06, "b": 0.03}, **flux), directe)

    def test_article_mis_a_jour(self):
        lien, ancien = "https://e.org/1", il_y_a(days=8)
        etat = etat_apres(self.collecter(a=rss(article("Alerte", lien, None, "Une <b>faille</b>, active"))))
        for resume in ("Une <b>faille</b>, active", " Une faille,\n<i>active</i>"):
            self.assertEqual(titres(self.collecter(etat, a=rss(article("Alerte", lien, ancien, resume)))), [])
        for modifie in (article("Alerte [Màj]", lien, ancien, "Une faille, active"), article("Alerte", lien, ancien, "Un ver")):
            r = self.collecter(etat, a=rss(modifie, article("Nouveau", "https://e.org/2")))
            self.assertEqual([(a.titre, a.date is None) for a in r.articles], [("Nouveau", False), (modifie["titre"], True)])
            self.assertEqual(r.comptes["mis à jour"], 1)
            self.assertEqual(titres(self.collecter(etat_apres(r), a=rss(modifie))), [])

    def test_deux_entrees_de_meme_adresse(self):
        for un, deux, date in (("A", "B", il_y_a(days=8)), ("B", "A", il_y_a(days=8)), ("A", "B", il_y_a(hours=1)),
                               ("B", "A", il_y_a(hours=1))):
            with self.subTest(premiere=un, date=date):
                paire = article(un, date=date), article(deux)
                r = self.collecter(a=rss(*paire))
                etat, traite = etat_apres(r), r.articles[0].titre
                self.assertEqual(titres(self.collecter(etat, a=rss(*paire))), [])
                reste = [a for a in paire if a["titre"] != traite]  # la version traitée a disparu
                self.assertEqual(titres(self.collecter(etat, a=rss(*reste))), [reste[0]["titre"]])

    def test_articles_sans_date_utilisable_en_dernier(self):
        dates = {"Sans": None, "31 février": "Mon, 31 Feb 2026 10:00:00 GMT", "An 10000": "9999-12-31T23:59:59-10:00",
                 "Futur": il_y_a(days=-40), "Ancien": il_y_a(hours=50)}
        with self.assertLogs("collecte", "WARNING") as journal:
            r = self.collecter(a=rss(*(article(t, f"https://e.org/{i}", d) for i, (t, d) in enumerate(dates.items()))))
        self.assertEqual(titres(r), ["Ancien", "Sans", "31 février", "An 10000", "Futur"])
        self.assertEqual([a.date for a in r.articles[1:]], [None] * 4)
        self.assertEqual(len(journal.output), 2)
        self.assertIn("31 Feb 2026", journal.output[0])

    def test_mise_a_jour_lisible_a_defaut_de_publication(self):
        atom = (b'<feed xmlns="http://www.w3.org/2005/Atom"><title>F</title><entry><title>A</title><published>hier</published>'
                b'<updated>2026-12-29T10:00:00+01:00</updated></entry></feed>')
        with self.assertLogs("collecte", "WARNING") as journal:
            r = self.collecter(a=atom)
        self.assertEqual(r.articles[0].date.isoformat(), "2026-12-29T09:00:00+00:00")
        self.assertEqual(len(journal.output), 1)

    def test_adresse_absente_ou_invalide(self):
        liens = {"Sans": "", "IPv6": "http://[invalide/x", "Script": "javascript:alert(1)", "": ""}
        with self.assertLogs("collecte", "WARNING") as journal:
            r = self.collecter(a=rss(*(article(t, lien) for t, lien in liens.items())))
        self.assertEqual([(a.identifiant, a.adresse) for a in r.articles],
                         [("titre:Sans", ""), ("titre:IPv6", ""), ("titre:Script", "")])
        self.assertEqual(len(journal.output), 3)
        self.assertIn("sans adresse ni titre", journal.output[-1])

    def test_dix_lectures_en_meme_temps_au_plus(self):
        barriere, verrou, actives, maximum = threading.Barrier(10), threading.Lock(), set(), []

        def telecharger(adresse, delai):
            with verrou:
                actives.add(adresse)
                maximum.append(len(actives))
                rang = len(maximum)
            if rang <= 40:
                barriere.wait(5)  # échoue si dix lectures ne sont pas en cours ensemble
            with verrou:
                actives.discard(adresse)
            return b"", f"délai dépassé ({delai} s)"

        with self.assertLogs("collecte", "ERROR") as journal:
            r = collecte.collecter(sources(*(f"s{i}" for i in range(41))), {}, MAINTENANT, telecharger)
        self.assertEqual((max(maximum), len(maximum)), (10, 41))
        self.assertEqual(r.articles, [])
        self.assertEqual(len(journal.output), 41)
        self.assertIn("délai dépassé (15 s)", journal.output[0])


class Reprise(unittest.TestCase):
    def collecter(self, etat, **flux):
        return collecte.collecter(sources(*flux), etat, MAINTENANT, reponses(**flux))

    def test_fenetre_de_chaque_source_depuis_sa_derniere_lecture(self):
        lectures = {"a": il_y_a(days=5), "b": il_y_a(days=1)}
        etat = {"sources": {f"https://{nom}.org/rss": {"derniere_lecture": d.isoformat()} for nom, d in lectures.items()}}

        def flux(nom):  # le deuxième : paru après la dernière lecture de « a », mais daté d'avant, à minuit
            return rss(*(article(f"{nom}{jours}", f"https://e.org/{nom}{jours}", il_y_a(days=jours)) for jours in (2, 5.2, 8, 8.1)))
        self.assertEqual(titres(self.collecter(etat, a=flux("a"), b=flux("b"), c=flux("c"))),
                         ["a2", "b2", "c2", "a5.2", "a8"])

    def test_article_en_echec_repris_hors_de_la_fenetre(self):
        flux = rss(article("A", "https://e.org/1", il_y_a(days=9)), article("B", "https://e.org/2", il_y_a(days=9)))
        r = self.collecter({"echecs": {"https://e.org/1": {"nombre": 2, "vu": "2026-12-29"}}}, a=flux)
        self.assertEqual(titres(r), ["A"])

    def test_article_abandonne_non_transmis_meme_modifie(self):
        etat = {"echecs": {"https://exemple.org/a": {"nombre": 3, "vu": "2026-12-29"}},
                "traites": {"https://exemple.org/a": {"empreinte": "ancienne", "vu": "2026-12-29"}}}
        r = self.collecter(etat, a=rss(article("A", resume="Modifié")))
        self.assertEqual(r.articles, [])
        self.assertEqual(r.comptes, {"récupérés": 1, "abandonnés": 1})


class Plafonds(unittest.TestCase):
    def collecter(self, etat=None, **volumes):
        """Un article par minute et par source ; les articles d'une même minute sont à égalité."""
        flux = {nom: rss(*(article(f"{nom}{i}", f"https://e.org/{nom}{i}", il_y_a(minutes=i)) for i in range(volume)))
                for nom, volume in volumes.items()}
        return collecte.collecter(sources(*flux), etat or {}, MAINTENANT, reponses(**flux))

    def test_800_articles_dont_300_d_une_source(self):
        with self.assertLogs("collecte", "WARNING") as journal:
            r = self.collecter(gros=300, **{f"s{i}": 50 for i in range(10)})
        self.assertEqual((len(r.articles), len(r.reportes)), (400, 400))
        self.assertEqual(sum(a.source == "gros" for a in r.articles), 37)  # 36 minutes de 11 articles, puis 4 de la 37e
        self.assertEqual(titres(r)[:2] + titres(r)[-1:], ["gros0", "s00", "s236"])
        motifs = {a.titre: motif for a, motif in r.reportes}
        self.assertEqual((motifs["gros50"], motifs["s336"]), ("plafond par source", "plafond du run"))
        self.assertEqual(len(journal.output), 400)
        self.assertTrue(any("gros50" in ligne and "plafond par source" in ligne for ligne in journal.output))

    def test_plafond_par_source_seul_puis_reprise(self):
        with self.assertLogs("collecte", "WARNING") as journal:
            r = self.collecter(gros=60, petit=1)
        self.assertEqual((len(r.articles), len(r.reportes), len(journal.output)), (51, 10, 10))
        self.assertEqual(titres(self.collecter(etat_apres(r), gros=60, petit=1)), [f"gros{i}" for i in range(50, 60)])

    def test_article_mis_a_jour_reporte_avant_les_dates(self):
        etat = {"traites": {"https://e.org/gros0": {"vu": "2026-12-29", "empreinte": "ancienne"}}}
        with self.assertLogs("collecte", "WARNING"):
            r = self.collecter(etat, gros=51)
        self.assertEqual([a.titre for a, _ in r.reportes], ["gros0"])


class SourcesEnErreur(unittest.TestCase):
    def test_chaque_cause_est_journalisee_et_les_autres_sources_sont_lues(self):
        flux = {"a": "HTTP 500", "b": b"du texte", "c": b"<html><head><title>x</title></head><body><p>Pause</p></body></html>",
                "d": rss(article("Imprévu", "https://e.org/d")), "e": rss(article("Lu"))}
        lire = collecte.lire_articles

        def lire_ou_echouer(contenu, source, maintenant):
            if source.nom == "d":
                raise RuntimeError("analyse impossible")
            return lire(contenu, source, maintenant)

        with self.assertLogs("collecte", "ERROR") as journal, mock.patch("collecte.lire_articles", lire_ou_echouer):
            r = collecte.collecter(sources(*flux), {}, MAINTENANT, reponses(**flux))
        self.assertEqual(titres(r), ["Lu"])
        for bilan, ligne, cause in zip(r.sources, journal.output, ("HTTP 500", "illisible", "illisible", "analyse impossible"),
                                       strict=False):
            with self.subTest(bilan.source.nom):
                self.assertIn(cause, bilan.erreur)
                self.assertIn(f"{bilan.source.nom} : {bilan.erreur}", ligne)
        self.assertEqual((len(journal.output), r.sources[-1].erreur), (4, ""))

    def test_flux_imparfait_ou_vide_sans_erreur(self):
        imparfait = rss(article("A")).replace(b"</channel></rss>", b"")
        with self.assertNoLogs("collecte", "ERROR"):
            r = collecte.collecter(sources("a", "b"), {}, MAINTENANT, reponses(a=imparfait, b=rss()))
        self.assertEqual(titres(r), ["A"])
        self.assertEqual([(s.erreur, s.etat, s.recuperes) for s in r.sources], [("", "correcte", 1), ("", "correcte", 0)])


class EtatDesSources(unittest.TestCase):
    def etat(self, reponse, lecture=None, dernier=None, **memoire):
        """L'état d'une source et la date de son dernier article, d'après son suivi."""
        dates = {"derniere_lecture": lecture, "dernier_article": dernier}
        suivi = {cle: date.isoformat() for cle, date in dates.items() if date}
        r = collecte.collecter(sources("a"), {"sources": {"https://a.org/rss": suivi}, **memoire}, MAINTENANT,
                               reponses(a=reponse))
        return r.sources[0].etat, r.sources[0].dernier_article

    def test_defaillante_apres_3_jours_ou_jamais_lue(self):
        # Jours du calendrier à Paris : le run a lieu le 30 à 6 h 17, et minuit à Paris vaut 23 h UTC la veille.
        with self.assertLogs("collecte", "ERROR"):
            self.assertEqual(self.etat("HTTP 500", lecture=il_y_a(days=2, hours=7))[0], "défaillante")
            self.assertEqual(self.etat("HTTP 500", lecture=il_y_a(days=2, hours=6))[0], "en erreur")
            self.assertEqual(self.etat("HTTP 500"), ("défaillante", None))
        self.assertEqual(self.etat(rss(article()), lecture=il_y_a(days=9))[0], "correcte")

    def test_muette_apres_30_jours(self):
        for jours, attendu in ((30, "correcte"), (31, "muette")):
            self.assertEqual(self.etat(rss(article(date=il_y_a(days=jours))))[0], attendu)
            self.assertEqual(self.etat(rss(), dernier=il_y_a(days=jours)), (attendu, il_y_a(days=jours)))
        self.assertEqual(self.etat(rss(article()), dernier=il_y_a(days=31)), ("correcte", il_y_a(hours=1)))

    def test_flux_jamais_date(self):
        flux, connu = rss(article(date=None)), {"https://exemple.org/a": {"nombre": 1, "vu": "2026-12-29"}}
        self.assertEqual(self.etat(flux, dernier=il_y_a(days=31)), ("correcte", MAINTENANT))
        self.assertEqual(self.etat(flux, dernier=il_y_a(days=31), echecs=connu)[0], "muette")
        self.assertEqual(self.etat(rss()), ("correcte", MAINTENANT))

    def test_article_futur_ne_masque_pas_une_source_muette(self):
        flux = rss(article("Salon", "https://e.org/1", il_y_a(days=-40)), article("Vieux", "https://e.org/2", il_y_a(days=31)))
        self.assertEqual(self.etat(flux)[0], "muette")


class SourceMalSaisie(unittest.TestCase):
    def test_ni_lue_ni_bloquante(self):
        a, meme_nom, meme_adresse = Source("a", "https://a.org/rss"), Source("a", "https://b.org/rss", "nom déjà utilisé"), \
            Source("c", "https://a.org/rss", "adresse déjà utilisée")
        etat = {"sources": {"https://a.org/rss": {"derniere_lecture": il_y_a(days=5).isoformat()},
                            "https://b.org/rss": {"derniere_lecture": il_y_a(hours=1).isoformat()}}}
        lues = []

        def telecharger(adresse, delai):
            lues.append(adresse)
            return rss(article("A", date=il_y_a(days=7))), ""

        with self.assertLogs("collecte", "ERROR") as journal:
            r = collecte.collecter([a, meme_nom, meme_adresse], etat, MAINTENANT, telecharger)
        self.assertEqual((lues, titres(r)), (["https://a.org/rss"], ["A"]))
        self.assertEqual([(s.etat, s.erreur, s.recuperes) for s in r.sources],
                         [("correcte", "", 1), ("défaillante", "nom déjà utilisé", 0), ("défaillante", "adresse déjà utilisée", 0)])
        self.assertEqual(len(journal.output), 2)


if __name__ == "__main__":
    unittest.main()
