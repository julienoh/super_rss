import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import collecte
import etat
from collecte import Source
from flux import MAINTENANT, article, il_y_a, reponses, rss, sources


def collecter(memoire, maintenant=MAINTENANT, **flux):
    return collecte.collecter(sources(*flux), memoire, maintenant, reponses(**flux))


class Fichier(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.chemin = Path(dossier.name) / "etat.json"

    def test_absent(self):
        with self.assertLogs("etat", "INFO") as journal:
            self.assertEqual(etat.charger(self.chemin), {})
        self.assertEqual([m.levelname for m in journal.records], ["INFO"])

    def test_illisible(self):
        for contenu in (b'{"traites": ', b"[]", b"\xff"):
            self.chemin.write_bytes(contenu)
            with self.subTest(contenu), self.assertLogs("etat", "ERROR"):
                self.assertEqual(etat.charger(self.chemin), {})

    def test_cles_des_autres_specs_conservees(self):
        memoire = {"sujets": {"é": 1}}
        etat.cloturer(memoire, collecter(memoire, a=rss()), [], {}, False, MAINTENANT)
        etat.enregistrer(memoire, self.chemin)
        self.assertEqual(etat.charger(self.chemin)["sujets"], {"é": 1})

    def test_ecriture_interrompue(self):
        etat.enregistrer({"traites": {}}, self.chemin)
        with self.assertRaises(TypeError):
            etat.enregistrer({"traites": {}, "sujets": object()}, self.chemin)
        with mock.patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
            etat.enregistrer({}, self.chemin)
        self.assertEqual(json.loads(self.chemin.read_text()), {"traites": {}})


class Cloturer(unittest.TestCase):
    def setUp(self):
        self.memoire = {}

    def lancer(self, maintenant=MAINTENANT, traites=None, echecs=None, en_echec=False, **flux):
        """Un run complet ; par défaut, tous les articles transmis sans échec sont traités."""
        r = collecter(self.memoire, maintenant, **flux)
        echecs = echecs or {}
        if traites is None:
            traites = [a.identifiant for a in r.articles if a.identifiant not in echecs]
        self.abandonnes = etat.cloturer(self.memoire, r, traites, echecs, en_echec, maintenant)
        return [a.titre for a in r.articles]

    def test_run_reussi(self):
        self.lancer(echecs={"https://e.org/2": False}, a=rss(article("A", "https://e.org/1"), article("B", "https://e.org/2")))
        self.assertEqual(self.memoire["traites"], {
            "https://e.org/1": {"vu": "2026-12-30", "empreinte": collecte.empreinte("A", "Résumé")}})
        self.assertEqual(self.memoire["echecs"], {"https://e.org/2": {"nombre": 1, "vu": "2026-12-30"}})
        self.assertEqual(self.memoire["sources"]["https://a.org/rss"]["derniere_lecture"], MAINTENANT.isoformat())
        self.assertEqual(self.lancer(a=rss(article("B", "https://e.org/2"))), ["B"])
        self.assertEqual(self.memoire["echecs"], {})

    def test_run_en_echec(self):
        self.lancer(a=rss(article("A")))
        traites, lecture = json.dumps(self.memoire["traites"]), self.memoire["sources"]["https://a.org/rss"]["derniere_lecture"]
        demain = MAINTENANT + timedelta(days=20)
        flux = rss(article("A", resume="Modifié"), article("B", "https://e.org/2", demain))
        self.assertEqual(self.lancer(demain, en_echec=True, a=flux), ["B", "A"])
        self.assertEqual(json.dumps(self.memoire["traites"]), traites)
        self.assertEqual(self.memoire["sources"]["https://a.org/rss"]["derniere_lecture"], lecture)
        self.assertEqual(self.lancer(demain, a=flux), ["B", "A"])
        self.assertEqual(self.lancer(demain, a=flux), [])

    def test_source_en_erreur_non_lue(self):
        with self.assertLogs("collecte", "ERROR"):
            self.lancer(a="HTTP 500")
        self.assertNotIn("derniere_lecture", self.memoire["sources"].get("https://a.org/rss", {}))

    def test_article_bloquant_abandonne_au_troisieme_echec(self):
        flux, refus = rss(article("A", date=None)), {"https://exemple.org/a": True}
        for essai in (1, 2):
            self.assertEqual(self.lancer(echecs=refus, en_echec=True, a=flux), ["A"])
            self.assertEqual(self.abandonnes, [])
        with self.assertLogs("etat", "WARNING") as journal:
            self.lancer(echecs=refus, en_echec=True, a=flux)
        self.assertEqual(self.abandonnes, list(refus))
        self.assertEqual(len(journal.output), 1)
        with self.assertNoLogs("etat", "WARNING"):
            self.assertEqual(self.lancer(a=flux), [])
        self.assertEqual(self.memoire["echecs"]["https://exemple.org/a"]["nombre"], 3)

    def test_echecs_non_comptes_dans_un_run_en_echec(self):
        def echecs(propres, service):
            return {f"https://e.org/{i}": i < propres for i in range(propres + service)}

        flux = rss(*(article(f"{i}", f"https://e.org/{i}") for i in range(12)))
        for cas, attendus in ((echecs(6, 0), 0), (echecs(0, 12), 0), (echecs(5, 7), 5)):
            with self.subTest(attendus=attendus, echecs=len(cas)):
                self.memoire = {}
                self.lancer(echecs=cas, en_echec=True, a=flux)
                self.assertEqual(len(self.memoire["echecs"]), attendus)

    def test_memoire_de_14_jours_apres_la_derniere_apparition(self):
        self.lancer(echecs={"https://e.org/2": True}, a=rss(article("A", "https://e.org/1"), article("B", "https://e.org/2")))
        self.lancer(MAINTENANT + timedelta(days=14), a=rss())
        self.assertEqual((len(self.memoire["traites"]), len(self.memoire["echecs"])), (1, 1))
        self.lancer(MAINTENANT + timedelta(days=15), en_echec=True, a=rss())
        self.assertEqual(len(self.memoire["traites"]), 1)
        self.lancer(MAINTENANT + timedelta(days=15), a=rss())
        self.assertEqual((self.memoire["traites"], self.memoire["echecs"]), ({}, {}))

    def test_panne_de_20_jours_sans_retour_d_un_article_traite(self):
        flux = rss(article("A", date=None), article("B", "https://e.org/2"))
        self.lancer(a=flux)
        for jours in (20, 21):
            self.assertEqual(self.lancer(MAINTENANT + timedelta(days=jours), a=flux), [])

    def test_dix_notations_en_echec_reviennent(self):
        flux = rss(*(article(f"{i}", f"https://e.org/{i}") for i in range(10)))
        self.lancer(echecs={f"https://e.org/{i}": True for i in range(10)}, a=flux)
        self.assertEqual(len(self.lancer(MAINTENANT + timedelta(days=5), a=flux)), 10)


class Reports(unittest.TestCase):
    def test_article_reporte_absent_des_traites(self):
        memoire = {}
        flux = rss(*(article(f"{i}", f"https://e.org/{i}", il_y_a(minutes=i)) for i in range(51)))
        with self.assertLogs("collecte", "WARNING"):
            r = collecter(memoire, a=flux)
        etat.cloturer(memoire, r, [a.identifiant for a in r.articles], {}, False, MAINTENANT)
        self.assertEqual(len(memoire["traites"]), 50)
        self.assertNotIn("https://e.org/50", memoire["traites"])


class DernierArticle(unittest.TestCase):
    def test_mis_a_jour_meme_par_un_run_en_echec(self):
        memoire = {}
        for heures, en_echec in ((48, False), (1, True)):
            r = collecter(memoire, a=rss(article(date=il_y_a(hours=heures))))
            etat.cloturer(memoire, r, [], {}, en_echec, il_y_a(hours=heures))
        self.assertEqual(memoire["sources"], {"https://a.org/rss": {
            "derniere_lecture": il_y_a(hours=48).isoformat(), "dernier_article": il_y_a(hours=1).isoformat()}})


class ListeDesSources(unittest.TestCase):
    def lancer(self, memoire, liste, en_echec=False, maintenant=MAINTENANT):
        flux = rss(article("Récent", "https://e.org/1", il_y_a(hours=71)), article("Ancien", "https://e.org/2", il_y_a(hours=73)))
        r = collecte.collecter(liste, memoire, maintenant, lambda adresse, delai: (flux, ""))
        etat.cloturer(memoire, r, [], {}, en_echec, maintenant)
        return [(a.titre, a.source) for a in r.articles]

    def test_source_ajoutee_modifiee_puis_retiree(self):
        for en_echec in (False, True):
            with self.subTest(en_echec=en_echec):
                memoire = {"sources": {"https://a.org/rss": {"derniere_lecture": il_y_a(days=9).isoformat()}}}
                self.assertEqual(self.lancer(memoire, [Source("a", "https://nouvelle.org/rss")], en_echec), [("Récent", "a")])
                self.assertEqual(list(memoire["sources"]), ["https://nouvelle.org/rss"])

    def test_suivi_d_une_source_mal_saisie_conserve(self):
        suivi = {"derniere_lecture": il_y_a(days=9).isoformat(), "dernier_article": il_y_a(days=9).isoformat()}
        memoire = {"sources": {"https://b.org/rss": dict(suivi)}}
        with self.assertLogs("collecte", "ERROR"):
            self.lancer(memoire, [*sources("a"), Source("a", "https://b.org/rss", "nom déjà utilisé"),
                                  Source("c", "https://a.org/rss", "adresse déjà utilisée")])
        self.assertEqual(memoire["sources"]["https://b.org/rss"], suivi)
        self.assertEqual(memoire["sources"]["https://a.org/rss"]["dernier_article"], il_y_a(hours=71).isoformat())


if __name__ == "__main__":
    unittest.main()
