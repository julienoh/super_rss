import json
import logging
import os
import tempfile
from datetime import datetime, timedelta, timezone
from functools import partial
from pathlib import Path
from unittest import mock

import audit
import pages

import reglages
import run
from collecte import collecter
from faux_llm import CLE, ROLES, AvecLLM, erreur, fiche
from flux import article, reponses, rss
from resultat import DEGRADE, ECHEC, PUBLIE, RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT

SITE = "https://julienoh.github.io/super_rss/"


class AvecRun(AvecLLM):
    """Un run complet dans un dossier temporaire : faux flux, faux OpenRouter, fausses pages."""

    def setUp(self):
        super().setUp()
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.racine = Path(dossier.name)
        self.sorties = self.racine / "sorties"
        self.regler(run, "RACINE", self.racine)
        self.regler(reglages, "ROLES", ROLES)
        self.regler(pages, "lire_page", lambda a, depart: pages.Lecture(f"TEXTEPAGE de {a.titre}", "page", "", 20))
        environnement = mock.patch.dict(os.environ, {
            "OPENROUTER_API_KEY": CLE, "TECHNOLOGIES_SUIVIES": "TECHNOSECRETE\nAUTRESECRETE", "GITHUB_OUTPUT": str(self.sorties),
            "GITHUB_EVENT_NAME": "schedule", "GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "7"})
        environnement.start()
        self.addCleanup(environnement.stop)
        (self.racine / "sources.opml").write_text('<opml><body><outline title="a" xmlUrl="https://a.org/rss"/></body></opml>')
        self.publier(1)

    def publier(self, *numeros):
        """Le contenu du seul flux suivi."""
        heure = datetime.now(timezone.utc) - timedelta(hours=1)
        self.flux(rss(*(article(f"Article {n}", f"https://ex{n}.org/a", heure) for n in numeros)))

    def flux(self, contenu):
        self.regler(run, "collecter", partial(collecter, telecharger=reponses(a=contenu)))

    def lancer(self, *arguments):
        """(code de sortie, dernière valeur transmise au workflow)."""
        self.sorties.unlink(missing_ok=True)
        with mock.patch("logging.basicConfig"):
            try:
                run.main(*arguments)
                code = 0
            except SystemExit as e:
                code = e.code
        return code, self.sorties.read_text(encoding="utf-8").strip() if self.sorties.exists() else ""

    @property
    def etat(self):
        return json.loads((self.racine / "etat.json").read_text(encoding="utf-8"))

    def lire(self, nom):
        return (self.racine / "site" / nom).read_text(encoding="utf-8")


class Creneau(AvecRun):
    def test_utile(self):
        def utile(jour, heure, *runs):
            etat = {"runs": [{"date": f"2026-12-{j}T{h}:00+00:00", "resultat": r} for j, h, r in runs]}
            return run.utile(etat, datetime.fromisoformat(f"2026-12-{jour}T{heure}:00+00:00"))

        self.assertTrue(run.utile({}, datetime.now(timezone.utc)))
        self.assertTrue(utile(30, "07:17", (30, "05:17", ECHEC)))
        self.assertTrue(utile(30, "05:17", (29, "05:17", PUBLIE)))
        for valeur in (PUBLIE, DEGRADE, RIEN_DE_NOUVEAU, RIEN_DE_PERTINENT):
            self.assertFalse(utile(30, "07:17", (30, "05:17", valeur), (30, "06:00", ECHEC)))
        self.assertFalse(utile(30, "00:00", (29, "10:47", PUBLIE)))  # 1 h du matin à Paris : encore la journée du 29
        self.assertTrue(utile(30, "05:17", (30, "00:00", PUBLIE)))

    def test_commande(self):
        self.assertEqual(self.lancer("creneau"), (0, "utile=oui"))
        self.assertFalse((self.racine / "etat.json").exists())
        self.lancer()
        avant, self.demandes[:] = (self.racine / "etat.json").read_bytes(), []
        self.assertEqual(self.lancer("creneau"), (0, "utile=non"))
        self.assertEqual(((self.racine / "etat.json").read_bytes(), self.demandes), (avant, []))


class Resultats(AvecRun):
    def verifier(self, valeur, bulletin=False, cloture=True):
        self.assertEqual(self.lancer(), (0, f"resultat={valeur}"))
        dernier = self.etat["runs"][-1]
        self.assertEqual(dernier["resultat"], valeur)
        self.assertEqual("bulletin" in self.etat, bulletin)
        self.assertEqual("sources" in self.etat, cloture)
        self.assertEqual("Veille en panne" in self.lire("feed.xml"), valeur == ECHEC)
        self.assertIn(f"Résultat : {valeur}", self.lire(f"journaux/{dernier['journal']}"))
        return dernier

    def test_publie(self):
        dernier = self.verifier(PUBLIE, bulletin=True)
        self.assertEqual({c: dernier[c] for c in ("notes", "retenus", "prix", "partiel")},
                         {"notes": 1, "retenus": 1, "prix": 0.002, "partiel": False})
        self.assertIn("https://ex1.org/a", self.etat["traites"])
        self.assertEqual(len(self.etat["sujets"]), 1)

    def test_degrade(self):
        self.publier(1, 2, 3)
        self.regles["notation"] = lambda contenu: erreur(400) if "Article 2" in contenu else fiche()
        self.verifier(DEGRADE, bulletin=True)
        self.assertNotIn("https://ex2.org/a", self.etat["traites"])

    def test_rien(self):
        self.publier()
        self.verifier(RIEN_DE_NOUVEAU)
        self.publier(1)
        self.regles["notation"] = fiche(sujet_ia=False, mouvement=False)
        self.verifier(RIEN_DE_PERTINENT)
        self.assertNotIn("sujets", self.etat)

    def test_arret_avant_la_collecte(self):
        self.acces["/key"] = (401, {"error": {"message": "refus"}})
        self.verifier(ECHEC, cloture=False)
        self.assertEqual(self.etat["panne"]["detail"], "401 refus")
        self.acces.clear()
        with mock.patch.dict(os.environ, {"TECHNOLOGIES_SUIVIES": " "}):
            self.verifier(ECHEC, cloture=False)
        self.assertIn("technologies", self.etat["panne"]["derniere_cause"])
        (self.racine / "sources.opml").unlink()
        self.verifier(ECHEC, cloture=False)
        self.assertEqual((self.etat["panne"]["runs"], self.demandes), (3, []))

    def test_erreur_imprevue(self):
        with mock.patch.object(run, "collecter", side_effect=KeyError("MESSAGE_PRIVE")):
            self.verifier(ECHEC, cloture=False)
        with mock.patch("sujets.synthetiser", side_effect=KeyError("MESSAGE_PRIVE")):
            dernier = self.verifier(ECHEC)
        self.assertEqual((self.etat["panne"]["cause"], self.etat["traites"], self.etat["runs"][-1]["prix"]), ("erreur interne", {}, 0.001))
        page = self.lire(f"journaux/{dernier['journal']}")
        self.assertRegex(page, r"KeyError, run\.py:\d+")
        for texte in (page, json.dumps(self.etat)):
            self.assertNotIn("MESSAGE_PRIVE", texte)


class Ecritures(AvecRun):
    def test_plantage(self):
        self.lancer()
        avant = (self.racine / "etat.json").read_bytes()
        self.publier(2)
        for cible in ("publication.composer_bulletin", "publication.ecrire_flux", "audit.composer_liste", "run.enregistrer"):
            with self.subTest(cible), mock.patch(cible, side_effect=OSError("MESSAGE_PRIVE")), self.assertLogs("run", "ERROR") as journal:
                self.assertEqual(self.lancer(), (1, ""))
                self.assertEqual((self.racine / "etat.json").read_bytes(), avant)
                self.assertNotIn("MESSAGE_PRIVE", "".join(journal.output))

    def test_journal_impossible(self):
        with mock.patch.object(audit, "composer_journal", side_effect=ValueError("MESSAGE_PRIVE")), self.assertLogs("run", "ERROR") as journal:
            self.assertEqual(self.lancer(), (0, f"resultat={PUBLIE}"))
            self.assertNotIn("Journal du", self.etat["bulletin"]["html"])
            self.assertNotIn("journal", self.etat["runs"][-1])
            self.assertIn("journal absent", self.lire("index.html"))
            self.regles["notation"] = erreur(402)
            self.publier(2)
            self.assertEqual(self.lancer(), (0, f"resultat={ECHEC}"))
        self.assertEqual(self.etat["panne"]["lien"], "https://github.com/o/r/actions/runs/7")
        self.assertNotIn("MESSAGE_PRIVE", "".join(journal.output))

    def test_etat_illisible(self):
        (self.racine / "etat.json").write_text("{")
        self.lancer()
        self.assertIn("etat : ", self.lire(f"journaux/{self.etat['runs'][-1]['journal']}"))
        self.assertFalse([h for h in logging.getLogger().handlers if isinstance(h, audit.Capture)])


class BoutEnBout(AvecRun):
    def test_deux_runs(self):
        journaux = self.racine / "site" / "journaux"
        journaux.mkdir(parents=True)
        (journaux / "2020-01-01_06h17_0.031-USD.html").touch()
        self.regles["notation"] = fiche(produit="TECHNOSECRETE 9", passage="PREUVESECRETE absente du texte de la page")
        self.assertEqual(self.lancer(), (0, f"resultat={PUBLIE}"))
        premier = self.etat["runs"][0]["journal"]
        self.assertIn(f'<a href="{SITE}journaux/{premier}">Journal du', self.etat["bulletin"]["html"])
        self.assertEqual([f.name for f in journaux.iterdir()], [premier])
        self.publier(2)
        self.regles["notation"] = erreur(402, f"clé {CLE} refusée")
        self.regler(run, "maintenant", lambda: datetime.now(timezone.utc) + timedelta(minutes=2))
        self.assertEqual(self.lancer(), (0, f"resultat={ECHEC}"))
        second = self.etat["runs"][1]["journal"]
        self.assertEqual(self.etat["panne"]["lien"], f"{SITE}journaux/{second}")
        self.assertIn(second, self.lire("feed.xml"))
        self.assertIn(premier, self.lire("feed.xml"))
        self.assertLess(self.lire("index.html").index(second), self.lire("index.html").index(premier))
        ecrits = "".join(f.read_text(encoding="utf-8") for f in self.racine.rglob("*") if f.suffix in (".json", ".html", ".xml"))
        for interdit in (CLE, "TEXTEPAGE", "PREUVESECRETE", "AUTRESECRETE"):
            self.assertNotIn(interdit, ecrits)
        self.assertIn("[clé]", ecrits)
        self.regles["notation"] = fiche()
        self.assertEqual(self.lancer(), (0, f"resultat={PUBLIE}"))
        self.assertNotIn("Veille en panne", self.lire("feed.xml"))
