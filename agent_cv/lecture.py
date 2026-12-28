"""Lecture d'un CV ou d'une offre : PDF avec texte, PDF scanné, fichier texte."""

import os
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

TAILLE_MIN = 4  # en points : au-dessous, le texte est invisible à l'œil nu
TEXTE_MIN = 40  # une page avec moins de caractères est traitée comme une image


@dataclass
class Document:
    texte: str
    pages_ocr: int = 0
    avertissements: list[str] = field(default_factory=list)


def lire_document(chemin) -> Document:
    chemin = Path(chemin)

    if not chemin.is_file():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}")
    if chemin.suffix.lower() == ".pdf":
        return lire_pdf(chemin)
    if chemin.suffix.lower() in (".txt", ".md"):
        return Document(lire_texte(chemin))

    raise ValueError(f"Format non pris en charge : {chemin.suffix} (PDF, TXT ou MD attendus)")


def lire_texte(chemin: Path) -> str:
    contenu = chemin.read_bytes()
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenu.decode("cp1252")  # anciens fichiers Windows


def lire_pdf(chemin) -> Document:
    document = Document("")
    morceaux, caches = [], 0

    with pdfplumber.open(chemin) as pdf:
        for page in pdf.pages:
            # Un texte minuscule peut servir à tromper un logiciel : on l'écarte et on le signale
            visible = page.filter(lambda o: o["object_type"] != "char" or o["size"] >= TAILLE_MIN)
            caches += len(page.chars) - len(visible.chars)
            texte = "\n".join(colonne.extract_text() or "" for colonne in colonnes(visible))

            if len(texte.strip()) < TEXTE_MIN and page.images:
                texte = lire_image(page.to_image(resolution=200).original)
                document.pages_ocr += 1

            morceaux.append(texte)

    document.texte = "\n".join(morceaux).strip()

    if caches:
        document.avertissements.append(f"{caches} caractères minuscules ignorés : texte caché possible.")
    if document.pages_ocr:
        document.avertissements.append(f"{document.pages_ocr} page(s) lue(s) par reconnaissance d'image : vérifie le texte.")
    if not document.texte:
        document.avertissements.append("Aucun texte lisible dans ce document.")

    return document


def colonnes(page) -> list:
    """Sépare une page en deux colonnes si une bande verticale vide la traverse.

    Sans cela, une ligne de gauche et une ligne de droite seraient mélangées.
    """
    mots = page.extract_words()
    if len(mots) < 30:
        return [page]

    bandes = []
    for x in range(int(page.width * 0.25), int(page.width * 0.75), 4):
        gauche = sum(m["x1"] <= x - 5 for m in mots)
        droite = sum(m["x0"] >= x + 5 for m in mots)
        # Bas du dernier mot qui traverse la bande : au-dessus se trouve l'en-tête du CV
        haut = max((m["bottom"] for m in mots if m["x0"] < x + 5 and m["x1"] > x - 5), default=0)
        if haut < page.height * 0.25 and min(gauche, droite) > len(mots) * 0.2:
            bandes.append((haut, x))

    if not bandes:
        return [page]

    haut = min(bandes)[0]
    possibles = [x for h, x in bandes if h == haut]
    x = possibles[len(possibles) // 2]  # au milieu de la bande vide

    parties = [(0, 0, page.width, haut), (0, haut, x, page.height), (x, haut, page.width, page.height)]
    return [page.crop(p) for p in parties if p[3] - p[1] > 1]


def lire_image(image) -> str:
    """Reconnaissance de caractères avec Tesseract (à installer à part)."""
    import pytesseract

    windows = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    commande = os.environ.get("TESSERACT_CMD") or (windows if os.path.exists(windows) else None)
    if commande:
        pytesseract.pytesseract.tesseract_cmd = commande

    try:
        return pytesseract.image_to_string(image, lang="fra+eng")
    except pytesseract.TesseractNotFoundError as erreur:
        raise RuntimeError("Ce CV est une image : installe Tesseract pour le lire (voir README).") from erreur
