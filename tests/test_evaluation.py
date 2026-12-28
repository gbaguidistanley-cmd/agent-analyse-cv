"""Les trois candidatures corrigées à la main doivent rester justes après chaque modification."""

import subprocess
import sys

from agent_cv.__main__ import principal
from tests.conftest import RACINE


def test_candidatures_corrigees_a_la_main():
    sortie = subprocess.run([sys.executable, str(RACINE / "evaluation" / "evaluer.py")], capture_output=True, text=True, encoding="utf-8")
    assert "Compétences : 32 statuts corrects sur 32" in sortie.stdout, sortie.stdout + sortie.stderr


def test_ligne_de_commande(exemples, tmp_path, capsys):
    rapport = tmp_path / "dossier" / "rapport.md"
    assert principal([str(exemples / "cv_exemple.pdf"), str(exemples / "offre_exemple.txt"), "--sans-ia", "--sortie", str(rapport)]) == 0
    assert "couverture de 57 %" in rapport.read_text(encoding="utf-8")
    assert principal(["absent.pdf", str(exemples / "offre_exemple.txt")]) == 1
    assert "Fichier introuvable" in capsys.readouterr().err
