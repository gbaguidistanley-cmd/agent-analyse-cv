"""Comparaison des compétences, sans IA : mêmes textes, même résultat, et une preuve pour chaque réponse."""

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DICTIONNAIRE = json.loads(Path(__file__).with_name("competences.json").read_text(encoding="utf-8"))

DEMONTREE, CITEE, ABSENTE = "démontrée", "citée", "absente"
ORDRE = {DEMONTREE: 0, CITEE: 1, ABSENTE: 2}
POIDS = {"requise": 2, "souhaitée": 1}

# Titres de rubriques reconnus dans un CV
RUBRIQUES = {
    "competences": ("competences", "competence", "skills", "savoir-faire", "outils", "logiciels", "technologies"),
    "pratique": ("experience", "experiences", "stage", "stages", "projet", "projets", "projects", "realisations", "parcours professionnel"),
    "formation": ("formation", "formations", "diplomes", "education", "etudes", "certifications"),
    "langues": ("langues", "languages"),
    "autre": ("profil", "a propos", "contact", "centres d'interet", "loisirs", "interets"),
}

FACULTATIF = re.compile(r"\b(souhaitee?s?|appreciee?s?|idealement|bonus|atout|nice to have)\b|\bun plus(?=\s*(?:[:.,;)]|$))")
NEGATION = re.compile(r"\b(?:pas de|pas d'|pas besoin de|sans(?! oublier)|aucune?|hors)\s+(?:\w+\s+){0,4}$")

# Noms d'une lettre ou ambigus : acceptés seulement dans une énumération ou après « langage », « en »...
AMBIGUS = {"C": "C", "R": "R", "Go": "Go|Golang", "SAS": "SAS", "Tableau": "Tableau", "Machine learning": "ML"}
AVANT = r"(?:^|[,;/(•·:|]\s*|-\s+|\b(?:[Ll]angages?|[Ee]n|[Ee]t|[Oo]u|[Aa]vec|[Ll]e|[Dd]u|[Ll]ogiciel)\s+)"
APRES = r"(?=\s*(?:$|[,;/)•·|]|:(?!\\)|\.\s*$|\(|(?:et|ou|pour|est)\b|appreci|souhait|requis|exige))"

NIVEAUX = ["", "a1", "a2", "b1", "b2", "c1", "c2"]  # niveaux européens ; "" : langue citée sans niveau
LANGUES = {"Anglais": "anglais|english", "Espagnol": "espagnol|spanish", "Allemand": "allemand|german", "Français": "francais|french"}


@dataclass
class Resultat:
    nom: str
    importance: str  # requise ou souhaitée
    statut: str  # démontrée, citée ou absente
    preuve: str = ""  # ligne du CV


def sans_accent(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.replace("’", "'"))
    return "".join(c for c in texte if not unicodedata.combining(c))


def simplifier(texte: str) -> str:
    """Minuscules et sans accents : pour comparer, jamais pour afficher."""
    return sans_accent(texte).lower()


def motif(alias: str) -> re.Pattern:
    # Bordures : « java » ne doit pas être trouvé dans « javascript », ni « c++ » coupé en « c »
    return re.compile(rf"(?<![a-z0-9+#.]){re.escape(alias)}(?![a-z0-9+#])")


COMPETENCES = [c for groupe in DICTIONNAIRE.values() for c in groupe]
MOTIFS = [(c["nom"], motif(alias)) for c in COMPETENCES for alias in c["alias"]]
MOTIFS_AMBIGUS = [(nom, re.compile(AVANT + rf"({formes})" + APRES)) for nom, formes in AMBIGUS.items()]
IMPLIQUE = {c["nom"]: c.get("implique", []) for c in COMPETENCES}


def reperer(ligne: str) -> tuple[str, list[tuple[int, int, str]]]:
    """Compétences nommées dans une ligne : (ligne sans accents, [(début, fin, nom), ...])."""
    texte = sans_accent(ligne)
    simple = texte.lower()
    places = [(m.start(), m.end(), nom) for nom, expression in MOTIFS for m in expression.finditer(simple)]
    # Ici la majuscule compte : « C » est un langage, « c » ne l'est pas
    places += [(m.start(1), m.end(1), nom) for nom, expression in MOTIFS_AMBIGUS for m in expression.finditer(texte)]

    return texte, sorted(p for p in places if not NEGATION.search(simple[: p[0]]))


def competences_de(ligne: str) -> set[str]:
    """Compétences d'une ligne de CV, avec celles qu'elles supposent (MySQL suppose SQL)."""
    trouvees = {nom for _, _, nom in reperer(ligne)[1]}

    a_traiter = list(trouvees)
    while a_traiter:
        for suivante in IMPLIQUE.get(a_traiter.pop(), []):
            if suivante not in trouvees:
                trouvees.add(suivante)
                a_traiter.append(suivante)

    return trouvees


def rubrique(ligne: str) -> str | None:
    """Nom de la rubrique si la ligne est un titre de CV, sinon None."""
    simple = re.sub(r"[^a-z' -]", "", simplifier(ligne)).strip()
    if not simple or len(simple.split()) > 4 or re.search(r"[\d,;.]", ligne):
        return None

    for nom, titres in RUBRIQUES.items():
        if any(simple == t or simple.startswith(t + " ") for t in titres):
            return nom
    return None


def lire_competences_cv(texte: str) -> dict[str, tuple[str, str]]:
    """Pour chaque compétence du CV : (statut, ligne qui le prouve)."""
    resultat = {}
    courante = "autre"

    for ligne in filter(None, map(str.strip, texte.splitlines())):
        courante = rubrique(ligne) or courante
        statut = DEMONTREE if courante == "pratique" else CITEE
        for nom in competences_de(ligne):
            # Une compétence utilisée dans un projet vaut mieux qu'une compétence seulement citée
            if nom not in resultat or (statut == DEMONTREE and resultat[nom][0] == CITEE):
                resultat[nom] = (statut, ligne.lstrip("-•·*– "))

    return resultat


def demandes(ligne: str) -> list[tuple[str, ...]]:
    """Compétences demandées par une ligne d'offre. « MySQL ou PostgreSQL » forme une seule demande."""
    texte, places = reperer(ligne)
    groupes, fin_precedente = [], None

    for debut, fin, nom in places:
        if groupes and nom in groupes[-1]:
            continue
        if groupes and re.fullmatch(r"\s*(?:ou|/)\s*", texte[fin_precedente:debut]):
            groupes[-1].append(nom)
        else:
            groupes.append([nom])
        fin_precedente = fin

    return [tuple(g) for g in groupes]


def lire_competences_offre(texte: str) -> dict[tuple[str, ...], str]:
    """Pour chaque demande de l'offre : « requise » ou « souhaitée »."""
    resultat = {}
    bloc_facultatif = liste_commencee = False

    for ligne in map(str.strip, texte.splitlines()):
        facultatif = bool(FACULTATIF.search(simplifier(ligne)))

        # Un titre comme « Serait un plus : » vaut pour toute la liste qui suit
        if ligne.endswith(":"):
            bloc_facultatif, liste_commencee = facultatif, False
        elif ligne:
            liste_commencee = True
        elif liste_commencee:
            bloc_facultatif = False  # une ligne vide termine la liste

        for groupe in demandes(ligne):
            importance = "souhaitée" if facultatif or bloc_facultatif else "requise"
            if resultat.get(groupe) != "requise":
                resultat[groupe] = importance

    return resultat


def niveaux_de_langue(texte: str) -> dict[str, tuple[str, str]]:
    """Langue -> (niveau européen, ligne), par exemple {"Anglais": ("b2", "Anglais : B2")}."""
    resultat = {}
    for ligne in texte.splitlines():
        simple = simplifier(ligne)
        for langue, noms in LANGUES.items():
            m = re.search(rf"\b([abc][12])\s+en\s+(?:{noms})\b|\b(?:{noms})\b(?:[^,;/]{{0,25}}?\b([abc][12])\b)?", simple)
            if m:
                niveau = m.group(1) or m.group(2) or ""
                if langue not in resultat or NIVEAUX.index(niveau) > NIVEAUX.index(resultat[langue][0]):
                    resultat[langue] = (niveau, ligne.strip())
    return resultat


def comparer(cv: str, offre: str) -> list[Resultat]:
    possedees = lire_competences_cv(cv)
    resultats = []

    for groupe, importance in lire_competences_offre(offre).items():
        # Dans un groupe « A ou B », la compétence la mieux prouvée suffit
        statut, preuve = min((possedees.get(nom, (ABSENTE, "")) for nom in groupe), key=lambda s: ORDRE[s[0]])
        resultats.append(Resultat(" ou ".join(groupe), importance, statut, preuve))

    niveaux_cv = niveaux_de_langue(cv)
    for langue, (demande, ligne) in niveaux_de_langue(offre).items():
        niveau, preuve = niveaux_cv.get(langue, ("", ""))
        suffisant = preuve and NIVEAUX.index(niveau) >= NIVEAUX.index(demande)
        importance = "souhaitée" if FACULTATIF.search(simplifier(ligne)) else "requise"
        resultats.append(Resultat(f"{langue} {demande.upper()}".strip(), importance, CITEE if suffisant else ABSENTE, preuve))

    return sorted(resultats, key=lambda r: (-POIDS[r.importance], ORDRE[r.statut], r.nom))


def couverture(resultats: list[Resultat]) -> int | None:
    """Part des compétences demandées présentes dans le CV, en %. Une compétence requise compte double."""
    total = sum(POIDS[r.importance] for r in resultats)
    if total == 0:
        return None
    return round(100 * sum(POIDS[r.importance] for r in resultats if r.statut != ABSENTE) / total)
