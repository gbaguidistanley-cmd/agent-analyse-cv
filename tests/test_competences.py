import pytest

from agent_cv.competences import (ABSENTE, CITEE, DEMONTREE, Resultat, comparer, competences_de, couverture, demandes,
                                  lire_competences_offre, niveaux_de_langue, rubrique)


@pytest.mark.parametrize("ligne, attendu", [
    ("Langages : Python, C, Java", {"Python", "C", "Java"}),
    ("Programmation en C++ et C#", {"C++", "C#"}),
    ("C/C++", {"C", "C++"}),
    ("Projet en C : gestion de tâches", {"C"}),
    ("Langage R apprécié.", {"R"}),
    ("Statistiques avec SAS, R", {"Statistiques", "SAS", "R"}),
    ("MySQL", {"MySQL", "SQL"}),  # connaître MySQL suppose de connaître SQL
    ("Next.js", {"Next.js", "React", "JavaScript"}),
    ("Pipelines de données", {"ETL"}),
    ("Power BI ou Tableau", {"Power BI", "Tableau"}),
])
def test_competences_trouvees(ligne, attendu):
    assert competences_de(ligne) == attendu


@pytest.mark.parametrize("ligne", [
    "Baccalauréat série C", "Permis C", "C'est un projet", "Niveau C1", r"Dossier C:\projets",
    "Service R&D", "R. Martin, responsable", "Let's go", "SAS au capital de 10 000 €",
    "Tableau de bord des ventes", "Dose de 500 ml", "Savoir exceller",
    "Pas de Java", "Sans connaissance préalable de Docker",
])
def test_pieges(ligne):
    assert competences_de(ligne) == set()


def test_alternatives_dans_une_offre():
    assert demandes("Python, MySQL ou PostgreSQL") == [("Python",), ("MySQL", "PostgreSQL")]


def test_competences_souhaitees():
    offre = "Profil :\n- SQL\nDocker serait un plus.\n\nSouhaité :\n- Airflow\n- Spark\n\nVous utilisez Git."
    assert lire_competences_offre(offre) == {
        ("SQL",): "requise", ("Docker",): "souhaitée", ("Airflow",): "souhaitée", ("Spark",): "souhaitée", ("Git",): "requise"}


@pytest.mark.parametrize("ligne, attendu", [
    ("Anglais : B2", {"Anglais": "b2"}),
    ("Niveau B2 en anglais", {"Anglais": "b2"}),
    ("Anglais B1, espagnol A2", {"Anglais": "b1", "Espagnol": "a2"}),
    ("Anglais technique", {"Anglais": ""}),
])
def test_niveaux_de_langue(ligne, attendu):
    assert {langue: niveau for langue, (niveau, _) in niveaux_de_langue(ligne).items()} == attendu


def test_rubriques():
    assert rubrique("EXPÉRIENCE PROFESSIONNELLE") == "pratique"
    assert rubrique("Compétences") == "competences"
    assert rubrique("Projet FitNova : application web, PHP") is None


def test_un_projet_prouve_mieux_qu_une_liste():
    cv = "COMPÉTENCES\nPython, Docker\nPROJETS\n- Analyse de données avec Python"
    statuts = {r.nom: (r.statut, r.preuve) for r in comparer(cv, "- Python\n- Docker\n- Kafka")}
    assert statuts["Python"] == (DEMONTREE, "Analyse de données avec Python")
    assert statuts["Docker"] == (CITEE, "Python, Docker")
    assert statuts["Kafka"] == (ABSENTE, "")


def test_couverture_une_competence_requise_compte_double():
    resultats = [Resultat("A", "requise", CITEE), Resultat("B", "requise", ABSENTE), Resultat("C", "souhaitée", DEMONTREE)]
    assert couverture(resultats) == 60  # (2 + 0 + 1) / 5
    assert couverture([]) is None
