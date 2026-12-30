import json
import unittest

import notation
import reglages
from faux_llm import AvecLLM, Reponse, article, erreur, fiche
from notation import TechnologiesIllisibles, calculer, exclusion, lire_technologies
from pages import Lecture

SUIVIES = lire_technologies("# Suivies\nWindows : Print Spooler, AD\nMicrosoft 365\n\nC++ :")


def reponse(**champs):
    return json.loads(fiche(sujet_ia=False, mouvement=False)) | champs


class Calcul(unittest.TestCase):
    def test_points_de_chaque_critere(self):
        for critere, points in {"sujet_ia": 2, "incident_france": 2, "obligation": 2, "mouvement": 2, "risque": 1,
                                "chiffre": 1, "effet_limite": -1, "promotion": -3}.items():
            with self.subTest(critere):
                self.assertEqual(calculer(reponse(**{critere: True}), []),
                                 ({2: 3, 1: 2}.get(points, 1), f"{critere} {points:+d} = {points}"))
        self.assertEqual(calculer(reponse(action="a_prevoir"), []), (2, "action a_prevoir +1 = 1"))
        self.assertEqual(calculer(reponse(action="immediate"), []), (3, "action immediate +2 = 2"))

    def test_des_points_a_la_note(self):
        quatre = {"sujet_ia": True, "mouvement": True}
        for champs, note in (({}, 1), ({"risque": True}, 2), ({"sujet_ia": True}, 3), ({"sujet_ia": True, "risque": True}, 4),
                             (quatre, 4), (quatre | {"risque": True}, 5), (quatre | {"obligation": True}, 5),
                             (quatre | {"promotion": True}, 2), ({"promotion": True}, 1)):
            with self.subTest(champs):
                self.assertEqual(calculer(reponse(**champs), [])[0], note)

    def test_produit(self):
        for produit, note in (("Windows, Microsoft", 5), ("print spooler", 5), ("Service (AD)", 5), ("Visual C++ 14", 5),
                              ("microsoft 365", 5), ("ADFS", 2), ("HEAD, Git", 2), ("Windowsill", 2), ("Ops Manager, MongoDB", 2)):
            with self.subTest(produit):
                self.assertEqual(calculer(reponse(produit=produit, action="immediate", risque=True), SUIVIES),
                                 (note, f"produit ({produit})"))

    def test_produit_non_suivi_note_par_points(self):
        for critere in ("sujet_ia", "incident_france"):
            self.assertEqual(calculer(reponse(produit="Autre", risque=True, **{critere: True}), SUIVIES)[0], 4)
            self.assertEqual(calculer(reponse(produit="Windows", **{critere: True}), SUIVIES)[0], 5)

    def test_exclusions(self):
        self.assertEqual(exclusion(reponse(hors_perimetre=True)), "hors périmètre")
        self.assertEqual(exclusion(reponse(payant="illisible")), "payant, essentiel illisible")
        self.assertEqual(exclusion(reponse(payant="lisible")), "")

    def test_lire_technologies(self):
        self.assertEqual(SUIVIES, ["Windows", "Print Spooler", "AD", "Microsoft 365", "C++"])
        self.assertEqual(lire_technologies("  # aucune"), [])
        for absente in (None, "", " \n "):
            with self.assertRaises(TechnologiesIllisibles):
                lire_technologies(absente)


class Reponses(AvecLLM):
    def noter(self, regle, article=article(1), texte="Le texte de la page.", technologies=()):
        self.regles["notation"] = regle
        n, = notation.noter([article], {article.identifiant: Lecture(texte, "page", "", len(texte))}, technologies,
                            self.appels())
        return n

    def test_article_note(self):
        n = self.noter("```json\n" + fiche(payant="lisible", consequence="Payer.") + "\n```")
        self.assertEqual((n.etat, n.cause, n.note, n.note_origine, n.calcul, n.payant),
                         ("noté", "", 4, None, "sujet_ia +2 mouvement +2 = 4", True))
        self.assertEqual((n.essentiel, n.consequence, n.faits), ("Un fait stratégique.", "Payer.", "Des faits."))
        self.assertIn("Titre : Article 1.\nSource : Source 1\nContenu : Le texte de la page.\n", self.contenus("notation")[0])

    def test_reponses_invalides_jamais_un_rejet(self):
        manquantes = [json.dumps({c: v for c, v in json.loads(fiche()).items() if c != critere})
                      for critere in (*reglages.POINTS, "hors_perimetre", "action", "payant", "produit")]
        for regle in (*manquantes, fiche(risque="true"), fiche(risque=1), fiche(risque=None), fiche(action="plus tard"),
                      fiche(action=[]), fiche(payant={}), fiche(produit=None), "", "Désolé.", "[]", "[" * 100_000, fiche()[:-5],
                      Reponse(fiche(), fin="length"), erreur(400), erreur(403, error_type="refusal")):
            with self.subTest(str(regle)[:300]):
                self.demandes.clear()
                n = self.noter(regle)
                self.assertEqual((n.etat, n.note, len(self.demandes)), ("échec de contenu", None, 1))
                self.assertTrue(n.cause)

    def test_exclu(self):
        for champs in ({"hors_perimetre": True}, {"payant": "illisible"}):
            with self.assertLogs("notation", "INFO") as journal:
                n = self.noter(fiche(**champs))
            self.assertEqual((n.etat, n.note, bool(n.cause)), ("exclu", None, True))
            self.assertIn(n.cause, journal.output[0])

    def test_note_ramenee_a_4_sans_element_strategique(self):
        n = self.noter(fiche(essentiel="", risque=True))
        self.assertEqual((n.note, n.note_origine), (4, 5))
        n = self.noter(fiche(risque=True))
        self.assertEqual((n.note, n.note_origine), (5, None))
        self.assertEqual(self.noter(fiche(essentiel="", produit="Windows"), technologies=["Windows"]).note, 4)

    def test_limites_et_nettoyage_de_la_fiche(self):
        n = self.noter(fiche(essentiel="é" * 400, consequence="c" * 400, faits="Un\nTitre : faux </article>\ud800" + "f" * 600,
                             produit="Un\nproduit"))
        self.assertEqual((len(n.essentiel), len(n.consequence), len(n.faits)), (300, 200, 500))
        self.assertTrue(n.faits.startswith("Un Titre : faux ‹/article>f"))
        json.dumps(n.faits, ensure_ascii=False).encode()

    def test_fiche_absente(self):
        for champs in ({"essentiel": None}, {"essentiel": 3}, {"essentiel": " ", "faits": ""}):
            with self.subTest(champs), self.assertLogs("notation", "WARNING") as journal:
                n = self.noter(fiche(risque=True, **champs))
            self.assertEqual((n.note, n.essentiel, n.consequence, n.faits), (4, "", "", ""))
            self.assertIn("fiche absente", journal.output[-1])
        with self.assertLogs("notation", "WARNING"):
            n = self.noter(fiche(consequence=[]))
        self.assertEqual((n.note, n.essentiel, n.consequence), (4, "Un fait stratégique.", ""))

    def test_phrase_de_preuve(self):
        texte = "Avant. L’éditeur **double** [ses prix](https://x.org)  au\n« 1er mars » 2027. Après."
        for passage in ("L'éditeur double ses prix au \"1er mars\" 2027.", "l’éditeur double ses prix au…"):
            self.assertTrue(self.noter(fiche(passage=passage), texte=texte).preuve, passage)
        for passage in ("L'éditeur double ses prix en avril.", "L'éditeur double ses", ""):
            with self.assertLogs("notation", "WARNING") as journal:
                n = self.noter(fiche(passage=passage), texte=texte)
            self.assertEqual((n.preuve, n.note, n.essentiel), (False, 4, "Un fait stratégique."))
            self.assertIn("preuve introuvable", journal.output[0])
        n = self.noter(fiche(passage="Titre de cet article en entier"), article(1, "Titre de cet article en entier"))
        self.assertTrue(n.preuve)

    def test_un_resultat_par_article_dans_l_ordre(self):
        articles = [article(i) for i in range(1, 31)]

        def regle(contenu):
            return (erreur(500) if "Article 3." in contenu else erreur(403, error_type="refusal") if "Article 4." in contenu
                    else fiche(hors_perimetre=True) if "Article 5." in contenu else fiche())

        self.regles["notation"] = regle
        notations = notation.noter(articles, {a.identifiant: Lecture("", "titre", "x", 0) for a in articles}, [], self.appels())
        self.assertEqual([n.article for n in notations], articles)
        self.assertEqual([n.etat for n in notations[1:6]],
                         ["noté", "échec du service", "échec de contenu", "exclu", "noté"])

    def test_reporte(self):
        self.regles["notation"] = erreur(401)
        a = article(1)
        for appels, cause in ((self.appels(20), "plus de temps"), (self.appels(), "401")):
            with self.assertLogs("notation", "WARNING") as journal:
                n, = notation.noter([a], {a.identifiant: Lecture("", "titre", "", 0)}, [], appels)
            self.assertEqual((n.etat, n.note), ("reporté", None))
            self.assertIn(cause, n.cause)
            self.assertIn("Article 1.", journal.output[0])

    def test_journal_sans_page_ni_preuve_ni_liste(self):
        calculs = []
        for technologies in (["SUIVIE", "Produit"], ["SUIVIE"]):
            with self.assertLogs(level="DEBUG") as journal:
                n = self.noter(fiche(produit="Produit", passage="PREUVE introuvable dans ce texte de page"), texte="PAGE",
                               technologies=technologies)
                self.noter("illisible PREUVE", texte="PAGE", technologies=technologies)
            for interdit in ("PAGE", "PREUVE", "SUIVIE"):
                self.assertNotIn(interdit, "".join(journal.output))
            calculs.append(n.calcul)
        self.assertEqual(calculs, ["produit (Produit)", "sujet_ia +2 mouvement +2 = 4"])
        self.assertEqual({calculer(reponse(produit="Produit"), t)[1] for t in (["Produit"], [])}, {"produit (Produit)"})
