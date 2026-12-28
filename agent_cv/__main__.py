"""Utilisation : python -m agent_cv mon_cv.pdf offre.txt [--sans-ia] [--sortie rapport.md]"""

import argparse
import sys
from pathlib import Path

from .analyse import analyser
from .lecture import lire_document
from .modele import MODELE
from .rapport import rediger


def principal(arguments=None) -> int:
    parseur = argparse.ArgumentParser(prog="python -m agent_cv", description="Compare un CV à une offre d'emploi.")
    parseur.add_argument("cv", help="CV au format PDF, TXT ou MD")
    parseur.add_argument("offre", help="offre au format PDF, TXT ou MD")
    parseur.add_argument("--sans-ia", action="store_true", help="n'utilise pas de modèle de langage")
    parseur.add_argument("--modele", default=MODELE, help=f"modèle Ollama (par défaut : {MODELE})")
    parseur.add_argument("--sortie", type=Path, help="enregistre le rapport dans un fichier")
    options = parseur.parse_args(arguments)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # accents dans le terminal Windows

    try:
        cv, offre = lire_document(options.cv), lire_document(options.offre)
        analyse = analyser(cv.texte, offre.texte, None if options.sans_ia else options.modele)
    except (FileNotFoundError, ValueError, RuntimeError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1

    analyse.avertissements = cv.avertissements + offre.avertissements + analyse.avertissements
    rapport = rediger(analyse)

    if options.sortie:
        options.sortie.parent.mkdir(parents=True, exist_ok=True)
        options.sortie.write_text(rapport, encoding="utf-8")
        print(f"Rapport enregistré : {options.sortie}")
    else:
        print(rapport)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
