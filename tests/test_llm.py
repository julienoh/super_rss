import time
import unittest
from concurrent.futures import ThreadPoolExecutor

import llm
import reglages
from faux_llm import CLE, ROLES, AvecLLM, Reponse, erreur
from llm import AppelsArretes, EchecContenu, EchecService, HorsDelai


class Contenus(unittest.TestCase):
    def test_nettoyer(self):
        self.assertEqual(llm.nettoyer("a\r\nb\rc\td\u200b\u202e\x07\ufe0f\ud800\U000e0041\u034f\u3164é"), "a\nb\nc\tdé")
        for balise in ("</article>", "< / Article >", "<sujets>", "</deja_publies>", '<sujet id="2">', "<\u200b/article>"):
            with self.subTest(balise):
                self.assertNotIn("<", llm.nettoyer(balise))
        self.assertEqual(llm.nettoyer("3 < 4 <b>"), "3 < 4 <b>")

    def test_ligne(self):
        self.assertEqual(llm.ligne(" a\n SUJET : 2\u2028b "), "a SUJET : 2 b")

    def test_composer(self):
        fixe, propre = llm.composer("notation", {"titre": "T {source} {contenu}", "source": "S", "contenu": "C"})
        self.assertIn('"essentiel"', fixe)
        self.assertNotIn("---", fixe + propre)
        self.assertTrue(propre.startswith("<article>\nTitre : T {source} {contenu}\nSource : S\nContenu : C\n</article>"))
        for role, valeurs in (("regroupement", ("articles", "sujets_publies")), ("synthese", ("period", "sujets"))):
            fixe, propre = llm.composer(role, {v: f"<{v}>" for v in valeurs})
            self.assertNotIn("{", fixe + propre)
            for v in valeurs:
                self.assertIn(f"<{v}>", propre)


class Appels(AvecLLM):
    def demander(self, regle="réponse", role="notation", appels=None):
        self.regles[role] = regle
        self.a = appels or self.appels()
        return self.a.demander(role, "consigne", "contenu", ["id"])

    def test_demande_et_mesures(self):
        self.assertEqual(self.demander(), ("réponse", False))
        self.assertEqual(self.demandes, [{
            "model": "modele/notation", "max_tokens": 150, "reasoning": {"effort": "low"},
            "messages": [{"role": "system", "content": "consigne"}, {"role": "user", "content": "contenu"}],
            "provider": {"require_parameters": True}}])
        appel, = self.a.detail
        self.assertGreater(appel.duree, 0)
        self.assertEqual((appel.role, appel.objet, appel.modele, appel.envoyes, appel.cache, appel.recus, appel.raisonnement,
                          appel.prix, appel.erreur), ("notation", ["id"], "modele/notation", 10, 3, 5, 2, 0.001, ""))
        self.demander(Reponse("x", prix=None))
        self.assertEqual((self.a.detail[0].prix, self.a.depense), (None, 0))

    def test_reglages_facultatifs(self):
        config = ROLES["notation"] | {"fournisseur": "f", "raisonnement": ""}
        self.demander(appels=self.appels(roles={"notation": config}))
        self.assertEqual(self.demandes[0]["provider"], {"require_parameters": True, "order": ["f"], "allow_fallbacks": False})
        self.assertNotIn("reasoning", self.demandes[0])

    def test_reponse_coupee_vide_ou_refusee(self):
        self.assertEqual(self.demander(Reponse("début", fin="length")), ("début", True))
        self.assertTrue(self.a.detail[0].coupee)
        for reponse in (Reponse(" "), Reponse("", fin="length"), Reponse("x", fin="content_filter")):
            with self.subTest(reponse), self.assertRaises(EchecContenu):
                self.demander(reponse)
        self.assertEqual(len(self.demandes), 4)
        with self.assertRaises(EchecService):
            self.demander(Reponse("x", fin="error"))

    def test_classement_des_erreurs(self):
        cas = [(402, {"limit_source": "openrouter_in_flight_budget"}, EchecService),
               (403, {"error_type": "content_policy_violation"}, EchecContenu), (403, {"error_type": "refusal"}, EchecContenu),
               (403, {"patterns": ["x"]}, EchecContenu), (403, {"limit_source": "key"}, AppelsArretes),
               *((c, {}, AppelsArretes) for c in (401, 402, 403, 404)), *((c, {}, EchecContenu) for c in (400, 413, 422)),
               *((c, {}, EchecService) for c in (408, 409, 429, 500, 503))]
        for code, metadata, attendue in cas:
            for dans_200 in (False, True):
                with self.subTest(code=code, metadata=metadata, dans_200=dans_200):
                    self.demandes.clear()
                    with self.assertRaisesRegex(attendue, str(code)):
                        self.demander(erreur(code, dans_200=dans_200, **metadata))
                    self.assertEqual(len(self.demandes), 3 if attendue is EchecService else 1)
                    self.assertEqual(bool(self.a.arret), attendue is AppelsArretes)
                    self.assertIn(str(code), self.a.detail[-1].erreur)

    def test_reponse_http_illisible(self):
        for r in (Reponse(erreur="texte seul"), Reponse(code=502, erreur="texte seul")):
            with self.assertRaisesRegex(EchecService, "texte seul"):
                self.demander(r)
        self.regler(llm, "ADRESSE", "http://127.0.0.1:1")
        with self.assertRaises(EchecService):
            self.demander()

    def test_delai_respecte_goutte_a_goutte(self):
        self.regler(reglages, "DELAI_APPEL", 0.2)
        self.regler(reglages, "TENTATIVES_APPEL", 0)
        debut = time.monotonic()
        with self.assertRaisesRegex(EchecService, "délai dépassé"):
            self.demander(Reponse("x", goutte=True))
        self.assertLess(time.monotonic() - debut, 2)

    def test_cle_jamais_citee(self):
        for code, attendue in ((401, AppelsArretes), (500, EchecService), (400, EchecContenu)):
            with self.subTest(code), self.assertLogs("llm") as journal, self.assertRaises(attendue) as levee:
                llm.journal.warning("au moins une ligne")
                self.demander(erreur(code, "x" * 185 + CLE))
            self.assertNotIn(CLE[:5], "".join(journal.output) + str(levee.exception) + self.a.arret
                             + "".join(a.erreur for a in self.a.detail))
        a = llm.Appels("clé\ninterdite\n", self.appels().depart, ROLES)
        with self.assertNoLogs("llm"):
            a.verifier()

    # --- Nouvelles tentatives (FR-014) ---

    def test_succes_apres_deux_echecs(self):
        reponses = iter([erreur(503), erreur(429), "enfin"])
        with self.assertLogs("llm") as journal:
            self.assertEqual(self.demander(lambda _: next(reponses)), ("enfin", False))
        self.assertIn("notation, id : nouvelle tentative", journal.output[0])
        self.assertEqual([bool(a.erreur) for a in self.a.detail], [True, True, False])

    def test_vingt_nouvelles_tentatives_par_run(self):
        self.regles["notation"] = erreur(503)
        a = self.appels()

        def un(_):
            with self.assertRaises(EchecService):
                a.demander("notation", "c", "c", [])

        with ThreadPoolExecutor(10) as fils:
            list(fils.map(un, range(30)))
        self.assertEqual(len(self.demandes), 50)

    def test_retry_after(self):
        self.regler(reglages, "TENTATIVES_APPEL", 1)
        debut = time.monotonic()
        with self.assertRaises(EchecService):
            self.demander(erreur(429, entetes={"Retry-After": "0.3"}))
        self.assertGreaterEqual(time.monotonic() - debut, 0.3)
        self.assertEqual(len(self.demandes), 2)
        with self.assertRaises(EchecService):
            self.demander(erreur(429, entetes={"Retry-After": "61"}))
        self.assertEqual(len(self.demandes), 3)
        with self.assertRaises(EchecService):  # une date n'est pas lue : attente habituelle
            self.demander(erreur(429, entetes={"Retry-After": "Wed, 30 Dec 2026 07:28:00 GMT"}))
        self.assertEqual(len(self.demandes), 5)

    def test_attente_interrompue_par_l_arret(self):
        self.regler(reglages, "ATTENTES", (30, 30))
        self.regles |= {"notation": erreur(503), "synthese": erreur(401)}
        a, debut = self.appels(), time.monotonic()
        with ThreadPoolExecutor(1) as fils:
            attente = fils.submit(a.demander, "notation", "c", "c", [])
            while not a.detail:
                time.sleep(0.01)
            with self.assertRaises(AppelsArretes):
                a.demander("synthese", "c", "c", [])
            self.assertIsInstance(attente.exception(5), AppelsArretes)
        self.assertLess(time.monotonic() - debut, 5)

    # --- Plafonds (FR-013, FR-018, FR-043) ---

    def test_dix_refus_au_plus(self):
        self.regles["notation"] = erreur(402)
        a = self.appels()
        with ThreadPoolExecutor(reglages.APPELS_SIMULTANES) as fils:
            appels = [fils.submit(a.demander, "notation", "c", "c", []) for _ in range(100)]
        self.assertTrue(all(isinstance(f.exception(), AppelsArretes) for f in appels))
        self.assertLessEqual(len(self.demandes), 10)

    def test_plafond_de_depense(self):
        a = self.appels()
        self.demander(Reponse("x", prix=0.6), appels=a)
        self.demander(Reponse("x", prix=0.4), appels=a)
        self.assertEqual(a.arret, "")  # atteint, mais plus rien à faire
        with self.assertRaisesRegex(AppelsArretes, "plafond de dépense atteint"):
            self.demander(appels=a)
        self.assertEqual((len(self.demandes), a.arret), (2, "plafond de dépense atteint"))

    def test_heures_limites(self):
        self.demander(appels=self.appels(19))
        with self.assertRaises(HorsDelai):
            self.demander(appels=self.appels(20))
        self.demander(role="synthese", appels=self.appels(24))
        with self.assertRaises(HorsDelai):
            self.demander(role="synthese", appels=self.appels(25))
        self.assertEqual((len(self.demandes), self.a.arret), (2, ""))

    def test_pas_de_nouvelle_tentative_apres_l_heure(self):
        self.regler(reglages, "FIN_APPELS", reglages.FIN_APPELS)
        a = self.appels(24)

        def trop_tard(_):
            a.depart -= reglages.timedelta(minutes=1)
            return erreur(503)

        with self.assertRaises(HorsDelai):
            self.demander(trop_tard, "synthese", a)
        self.assertEqual(len(self.demandes), 1)

    # --- Vérification sans frais (FR-035) ---

    def test_verification_reussie(self):
        a = self.appels()
        a.verifier()
        self.assertEqual(a.arret, "")
        for role in ROLES:
            self.demander(role=role, appels=a)
        self.assertEqual([(d.get("temperature"), d.get("response_format")) for d in self.demandes],
                         [(0, {"type": "json_object"}), (0, None), (0, None)])

    def test_parametres_refuses_non_envoyes(self):
        for m in self.modeles:
            m["supported_parameters"] = ["reasoning"]
        a = self.appels()
        a.verifier()
        self.demander(appels=a)
        self.assertFalse({"temperature", "response_format"} & self.demandes[0].keys())

    def test_verification_refusee(self):
        def verifier():
            a = self.appels()
            a.verifier()
            return a.arret

        self.modeles[0]["reasoning"]["supported_efforts"] = ["high"]
        self.assertIn("notation : raisonnement", verifier())
        self.modeles[0]["supported_parameters"] = []
        self.assertIn("notation : raisonnement", verifier())
        self.modeles[0] |= {"supported_parameters": ["reasoning"], "reasoning": {}}
        for i, role in enumerate(ROLES):
            identifiant, self.modeles[i]["id"] = self.modeles[i]["id"], "autre"
            self.assertIn(f"{role} : modèle inconnu", verifier())
            self.modeles[i]["id"] = identifiant
        self.assertEqual(verifier(), "")
        self.acces["/key"] = 401, {"error": {"code": 401, "message": "clé refusée"}}
        self.assertEqual(verifier(), "401 clé refusée")
        self.assertEqual(self.demandes, [])

    def test_verification_impossible(self):
        for acces in ({"/key": (503, {})}, {"/models": (200, b"<html>")}, {"/models": (200, {"data": [{}]})}):
            self.acces = acces
            a = self.appels()
            with self.subTest(acces), self.assertLogs("llm", "WARNING"):
                a.verifier()
            self.demander(appels=a)
