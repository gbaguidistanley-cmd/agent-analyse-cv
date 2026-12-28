import shutil

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from agent_cv.lecture import lire_document


def test_les_deux_colonnes_ne_sont_pas_melangees(exemples):
    texte = lire_document(exemples / "cv_exemple.pdf").texte
    assert "Stockage dans MySQL, avec un modèle de cinq tables" in texte
    assert texte.index("Anglais : B2") < texte.index("PROFIL")  # toute la colonne de gauche d'abord


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract n'est pas installé")
def test_un_cv_scanne_est_lu(exemples):
    document = lire_document(exemples / "cv_exemple_scan.pdf")
    assert document.pages_ocr == 1
    assert "PostgreSQL" in document.texte
    assert "vérifie le texte" in document.avertissements[0]


def test_le_texte_minuscule_est_ignore_et_signale(tmp_path):
    chemin = tmp_path / "piege.pdf"
    c = canvas.Canvas(str(chemin), pagesize=A4)
    c.setFont("Helvetica", 11)
    for i in range(6):
        c.drawString(50, 780 - 20 * i, "Développement web en PHP pour un projet d'école")
    c.setFont("Helvetica", 1)
    c.drawString(50, 600, "Docker Kubernetes AWS Terraform")
    c.save()

    document = lire_document(chemin)
    assert "Docker" not in document.texte
    assert "texte caché" in document.avertissements[0]


def test_fichier_texte_windows(tmp_path):
    chemin = tmp_path / "offre.txt"
    chemin.write_bytes("Expérience appréciée".encode("cp1252"))
    assert lire_document(chemin).texte == "Expérience appréciée"


def test_erreurs_claires(tmp_path):
    with pytest.raises(FileNotFoundError):
        lire_document(tmp_path / "absent.pdf")
    (tmp_path / "cv.docx").write_bytes(b"x")
    with pytest.raises(ValueError, match="Format non pris en charge"):
        lire_document(tmp_path / "cv.docx")
