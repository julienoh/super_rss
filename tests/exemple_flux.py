"""Écrit DOSSIER/feed.xml, un flux fictif à ouvrir dans un lecteur RSS (specs/003-publication-alertes/quickstart.md)."""

import sys
from collections import Counter
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import publication
import sujets
from collecte import Collecte, EtatSource, Source
from faux_llm import noter, publie
from flux import MAINTENANT
from resultat import DEGRADE, ECHEC, Resultat


def sujet(titre, *notations, texte="Un résumé stratégique, en deux ou trois phrases. Il développe le titre.", ancien=None, **champs):
    s = sujets.former(list(notations), ancien)
    s.titre, s.texte = titre, texte
    for nom, valeur in champs.items():
        setattr(s, nom, valeur)
    return s


payant = noter(5)
payant.payant = True
exemples = [
    sujet("Plusieurs sources et deux conséquences", noter(1, 5), noter(2), noter(3),
          explicite="ce que l'article écrit lui-même.", deduite="ce que le modèle en déduit."),
    sujet("Sujet déjà paru", noter(4), ancien=publie(), deduite="une seule conséquence."),
    sujet("Article payant, avec <b>balises</b> & « guillemets »", payant),
    sujet("Sujet sans texte de synthèse", noter(6), texte=""),
    sujet("Sujet sans élément stratégique", noter(7, essentiel=""), texte="Une phrase factuelle."),
]
collecte = Collecte([], [], set(), [EtatSource(Source("Source muette", ""), "muette", "", 0, MAINTENANT),
                                    EtatSource(Source("Source correcte", ""), "correcte", "", 1, MAINTENANT)], Counter())
degrade = Resultat(DEGRADE, detail="2 notations en échec")
etat = {}
publication.suivre(etat, degrade, MAINTENANT, publication.composer_bulletin(
    exemples, degrade, collecte, MAINTENANT, ("https://example.org/journal", "0,031 $")))
demain = MAINTENANT + timedelta(days=1)
publication.suivre(etat, Resultat(ECHEC, "appels LLM arrêtés", "402 Insufficient credits"), demain, lien="https://example.org/run")
publication.ecrire_flux(etat, Path(sys.argv[1]) / "feed.xml", demain)
