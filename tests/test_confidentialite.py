import pytest

from agent_cv.confidentialite import masquer


@pytest.mark.parametrize("texte, categorie", [
    ("camille.exemple+cv@example.com", "e-mail"),
    ("06 39 98 12 34", "téléphone"),
    ("+33 (0)6 39 98 12 34", "téléphone"),
    ("https://www.linkedin.com/in/camille", "lien"),
    ("github.com/camille", "lien"),
    ("12 bis, rue des Essais", "adresse"),
    ("75000 Paris", "code postal"),
    ("Née le 4 mars 2004", "naissance"),
    ("Étudiante, 21 ans", "âge"),
])
def test_chaque_information_est_masquee(texte, categorie):
    masque, compte = masquer(texte)
    assert f"[{categorie}]" in masque
    assert compte == {categorie: 1}


def test_le_nom_est_masque_partout():
    masque, _ = masquer("Camille EXEMPLE\nProfil\nCamille a suivi un stage. CAMILLE EXEMPLE")
    assert "camille" not in masque.lower() and "exemple" not in masque.lower()


@pytest.mark.parametrize("texte", ["10 ans d'expérience", "40 000 mesures", "Python, SQL, 2025-2027", "24 mois"])
def test_le_reste_est_conserve(texte):
    assert masquer(texte) == (texte, {})
