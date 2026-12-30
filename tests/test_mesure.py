import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs" / "jeu-reference"))

import mesure
from faux_llm import AvecLLM, erreur

ETIQUETTES = {"R1": "E1", "R2": "E1", "R3": "E1", "R4": "E2", "R5": "E2", "R6": "R6"}


class Groupes(AvecLLM):
    def mesurer(self, regle, essais=2):
        self.regles["regroupement"] = regle
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            mesure.mesurer_groupes(self.appels(), essais)
        return sortie.getvalue()

    def test_juger(self):
        for groupes, attendu in (
                ([["R1", "R2", "R3"], ["R4", "R5"], ["R6"]], (["E1", "E2"], [], [])),
                ([["R1", "R2"], ["R3"], ["R4", "R5", "R99"], ["R6"]], (["E2"], ["E1"], [])),
                ([["R1", "R2", "R3", "R6"], ["R4"], ["R5"]], (["E1"], ["E2"], [["R1", "R2", "R3", "R6"]])),
                ([["R1"], ["R4", "R5"]], (["E2"], [], []))):
            with self.subTest(groupes):
                self.assertEqual(mesure.juger(groupes, ETIQUETTES), attendu)

    def test_etiquettes(self):
        e = mesure.lire_etiquettes()
        self.assertEqual([e[i] for i in ("R12", "R14", "R07", "R39", "R18", "R73", "R83", "R81", "R35", "R49")],
                         ["E01", "E01", "R07", "R39", "R18", "E09", "E09", "R81", "E11", "E11"])

    def test_reponse_parfaite_un_seul_groupe_ou_aucun(self):
        candidats = [n.article.identifiant for n in mesure.lire_candidats()]
        rangs = {}
        for rang, i in enumerate(candidats, 1):
            rangs.setdefault(mesure.lire_etiquettes().get(i), []).append(str(rang))
        parfaite = "\n".join(", ".join(r) for e, r in rangs.items() if e and len(r) > 1)
        self.assertRegex(self.mesurer(parfaite), r"TOTAL : 26/26 événements réunis \(100%\), 0 groupe\(s\) mêlé")
        tout = ", ".join(str(n) for n in range(1, len(candidats) + 1))
        self.assertRegex(self.mesurer(tout), r"TOTAL : 26/26 .*, 2 groupe\(s\) mêlé")
        self.assertRegex(self.mesurer("AUCUN"), r"TOTAL : 0/26 .*, 0 groupe\(s\) mêlé\(s\), 0 échec")

    def test_echec_compte_comme_dispersion(self):
        with self.assertLogs("sujets", "ERROR"):
            sortie = self.mesurer(erreur(400), essais=1)
        self.assertIn("Essai 1 : ÉCHEC", sortie)
        self.assertRegex(sortie, r"TOTAL : 0/13 .* 1 échec")
