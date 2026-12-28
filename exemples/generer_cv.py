"""Crée les CV d'exemple. La personne, l'école et les projets sont inventés.

Usage : python exemples/generer_cv.py
"""

from pathlib import Path

import pdfplumber
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ICI = Path(__file__).parent

GAUCHE = [
    ("CONTACT", ["camille.exemple@example.com", "06 39 98 12 34", "12 rue des Essais", "75000 Paris"]),
    ("COMPÉTENCES", ["Python, SQL, Java", "MySQL, PostgreSQL", "Pandas, NumPy", "Git, Linux", "Excel", "Méthode agile"]),
    ("LANGUES", ["Français : langue maternelle", "Anglais : B2"]),
    ("INTÉRÊTS", ["Escalade", "Photographie"]),
]

DROITE = [
    ("PROFIL", ["Élève ingénieure en 2e année d'informatique, je cherche une alternance",
                "de deux ans dans le traitement de données."]),
    ("PROJETS", [
        "Suivi de la qualité de l'air (projet d'école, 2026)",
        "- Collecte de 40 000 mesures avec Python et nettoyage avec Pandas",
        "- Stockage dans MySQL, avec un modèle de cinq tables",
        "- Présentation des résultats à un groupe de 20 personnes",
        "",
        "Gestion d'une bibliothèque (projet d'école, 2025)",
        "- Application Java reliée à une base PostgreSQL",
        "- Suivi du code avec Git, à quatre personnes",
    ]),
    ("EXPÉRIENCE", [
        "Équipière polyvalente, restauration rapide (été 2025)",
        "- Service de 200 clients par jour en équipe de six",
    ]),
    ("FORMATION", [
        "Cycle ingénieur, École Exemple, Paris (2025-2028)",
        "Baccalauréat général, mathématiques et NSI (2023)",
    ]),
]


def dessiner(chemin: Path) -> None:
    c = canvas.Canvas(str(chemin), pagesize=A4, invariant=1)
    c.setTitle("CV d'exemple")
    largeur, hauteur = A4

    c.setFillColor(HexColor("#0e7490"))
    c.setFont("Helvetica-Bold", 24)
    c.drawString(40, hauteur - 60, "Camille EXEMPLE")
    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica", 12)
    c.drawString(40, hauteur - 80, "Élève ingénieure en informatique")

    for x, rubriques in ((40, GAUCHE), (225, DROITE)):
        y = hauteur - 125
        for titre, lignes in rubriques:
            c.setFont("Helvetica-Bold", 11)
            c.setFillColor(HexColor("#0e7490"))
            c.drawString(x, y, titre)
            c.setFillColor(HexColor("#222222"))
            y -= 18
            for ligne in lignes:
                c.setFont("Helvetica", 10)
                c.drawString(x, y, ligne)
                y -= 15
            y -= 12
    c.save()


def numeriser(source: Path, cible: Path) -> None:
    """Transforme le PDF en simple image, comme un CV passé au scanner."""
    with pdfplumber.open(source) as pdf:
        image = pdf.pages[0].to_image(resolution=170).original.convert("L")
    c = canvas.Canvas(str(cible), pagesize=A4, invariant=1)
    c.drawImage(ImageReader(image), 0, 0, *A4)
    c.save()


if __name__ == "__main__":
    dessiner(ICI / "cv_exemple.pdf")
    numeriser(ICI / "cv_exemple.pdf", ICI / "cv_exemple_scan.pdf")
    print("CV d'exemple créés.")
