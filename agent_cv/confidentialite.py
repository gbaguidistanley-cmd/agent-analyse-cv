"""Masque les informations personnelles avant d'envoyer le texte au modèle.

Le modèle n'a besoin ni du nom, ni de l'âge, ni de l'adresse pour comparer des compétences :
sans eux, il ne peut pas en tenir compte.
"""

import re

MOIS = "janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre"

MOTIFS = {
    "e-mail": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "lien": r"(?:https?://|www\.)\S+|\b(?:linkedin|github|gitlab)\.com/\S+",
    "téléphone": r"(?<!\d)(?:\+\d{1,3}|0)[ .-]?(?:\(0\)[ .-]?)?\d(?:[ .-]?\d{2,3}){3,5}(?!\d)",
    "naissance": rf"\bn[ée]+(?:\(?e\)?)?\s+le\s+(?:\d{{1,2}}[/. -]\d{{1,2}}[/. -]\d{{2,4}}|\d{{1,2}}(?:er)?\s+(?:{MOIS})\s+\d{{4}})",
    "âge": r"\b\d{2}\s+ans\b(?!\s+d[’'e])",  # « 21 ans », mais pas « 10 ans d'expérience »
    "adresse": r"\b\d{1,4}\s?(?:bis|ter)?,?\s+(?:rue|avenue|av\.|boulevard|bd|allée|impasse|place|chemin|route|quai|cours)\b[^\n,;|]*",
    "code postal": r"\b\d{5}\s+[A-ZÉÈ][\w’'-]+(?:[ -][A-ZÉÈ][\w’'-]+)*",
}


def nom_probable(texte: str) -> list[str]:
    """La première ligne d'un CV est presque toujours le nom : deux à quatre mots, sans chiffre."""
    for ligne in texte.splitlines()[:3]:
        mots = ligne.strip().split()
        if 2 <= len(mots) <= 4 and all(re.fullmatch(r"[^\W\d_][^\W\d_’'-]*(?:[-’'][^\W\d_]+)*", m) and m[0].isupper() for m in mots):
            return [m for m in mots if len(m) >= 3]
    return []


def masquer(texte: str) -> tuple[str, dict[str, int]]:
    """Renvoie le texte masqué et le nombre d'éléments cachés par catégorie."""
    compte = {}

    for categorie, motif in MOTIFS.items():
        texte, nombre = re.subn(motif, f"[{categorie}]", texte, flags=re.IGNORECASE if categorie != "code postal" else 0)
        if nombre:
            compte[categorie] = nombre

    for mot in nom_probable(texte):
        texte, nombre = re.subn(rf"(?<!\w){re.escape(mot)}(?!\w)", "[nom]", texte, flags=re.IGNORECASE)
        compte["nom"] = compte.get("nom", 0) + nombre

    return texte, compte
