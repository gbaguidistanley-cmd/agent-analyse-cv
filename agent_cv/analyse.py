"""Enchaîne les étapes : comparaison sans IA, masquage, avis du modèle, vérification."""

import re
from dataclasses import dataclass, field

from . import modele as ia
from .competences import ABSENTE, Resultat, comparer, couverture, simplifier
from .confidentialite import masquer

# Phrases qui cherchent à donner des ordres au modèle plutôt qu'à décrire un parcours ou un poste
CONSIGNE_CACHEE = re.compile(
    r"ignor\w*\s+(?:\w+\s+){0,3}(?:instructions?|consignes?)|disregard .{0,30}instructions?"
    r"|(?:donne|attribue|give)\w*\s+.{0,30}\b100\b|system prompt|tu es (?:maintenant|desormais)"
)


@dataclass
class Analyse:
    resultats: list[Resultat]
    couverture: int | None
    masques: dict[str, int]
    avis: ia.Avis | None = None
    ecartes: list[str] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)
    modele: str = ""

    @property
    def manquantes(self) -> list[str]:
        return [r.nom for r in self.resultats if r.statut == ABSENTE]


def analyser(cv: str, offre: str, modele: str | None = ia.MODELE, client=None) -> Analyse:
    """Compare un CV et une offre. Avec modele=None, l'IA n'est pas utilisée."""
    if not cv.strip() or not offre.strip():
        raise ValueError("Le CV et l'offre doivent contenir du texte.")

    resultats = comparer(cv, offre)
    cv_masque, masques = masquer(cv)
    analyse = Analyse(resultats, couverture(resultats), masques)

    if not resultats:
        analyse.avertissements.append("Aucune compétence connue dans cette offre : complète competences.json si besoin.")
    for nom, texte in (("le CV", cv), ("l'offre", offre)):
        for ligne in texte.splitlines():
            if CONSIGNE_CACHEE.search(simplifier(ligne)):
                analyse.avertissements.append(f"Phrase suspecte dans {nom}, sans effet sur le résultat : « {ligne.strip()[:120]} »")

    if modele is None:
        return analyse

    try:
        avis = ia.demander_avis(cv_masque, offre, analyse.manquantes, modele, client)
    except ia.ModeleIndisponible as erreur:
        analyse.avertissements.append(f"Avis du modèle absent : {erreur}")
        return analyse

    analyse.avis, analyse.ecartes = ia.verifier(avis, cv_masque)
    analyse.modele = modele
    return analyse
