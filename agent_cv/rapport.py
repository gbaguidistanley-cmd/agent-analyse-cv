"""Rapport au format Markdown."""

from .analyse import Analyse
from .competences import ABSENTE, CITEE, DEMONTREE, LANGUES

SYMBOLES = {DEMONTREE: "✅ démontrée", CITEE: "🟡 citée", ABSENTE: "❌ absente"}


def cellule(texte: str, longueur: int = 110) -> str:
    texte = " ".join(texte.replace("|", "/").split())
    return texte if len(texte) <= longueur else texte[: longueur - 1].rstrip() + "…"


def rediger(analyse: Analyse) -> str:
    lignes = ["# CV et offre : comparaison", ""]

    if analyse.couverture is not None:
        presentes = len(analyse.resultats) - len(analyse.manquantes)
        lignes += [f"**{presentes} compétences demandées sur {len(analyse.resultats)}** se trouvent dans le CV, "
                   f"soit une couverture de {analyse.couverture} % (une compétence requise compte double).", ""]

    for avertissement in analyse.avertissements:
        lignes += [f"> ⚠️ {avertissement}", ""]

    if analyse.resultats:
        lignes += ["| Compétence | Dans l'offre | Dans le CV | Preuve |", "| --- | --- | --- | --- |"]
        lignes += [f"| {r.nom} | {r.importance} | {SYMBOLES[r.statut]} | {cellule(r.preuve)} |" for r in analyse.resultats]
        lignes.append("")

    citees = [r.nom for r in analyse.resultats if r.statut == CITEE and r.nom.split()[0] not in LANGUES]
    if citees:
        lignes += ["## À illustrer", "", f"Présentes dans le CV, mais dans aucun projet ni aucune expérience : {', '.join(citees)}.", ""]
    if analyse.manquantes:
        lignes += ["## À préparer", "", f"Demandées et absentes du CV : {', '.join(analyse.manquantes)}.",
                   "Si tu les maîtrises, ajoute-les avec un exemple. Sinon, ne les ajoute pas : prépare ta réponse.", ""]

    if analyse.avis:
        lignes += ["## Avis du modèle, à relire", "", f"Rédigé par `{analyse.modele}` sur cet ordinateur.", ""]
        if analyse.ecartes:
            lignes += [f"{len(analyse.ecartes)} remarque(s) écartée(s) : la phrase citée n'existe pas dans le CV.", ""]
        if analyse.avis.points_forts:
            lignes += ["**Points forts**", ""]
            lignes += [f"- {cellule(p.constat, 300)}\n  « {cellule(p.citation, 300)} »" for p in analyse.avis.points_forts] + [""]
        if analyse.avis.conseils:
            lignes += ["**Conseils**", ""] + [f"- {cellule(c, 400)}" for c in analyse.avis.conseils] + [""]
        if analyse.avis.questions:
            lignes += ["**Questions possibles en entretien**", ""] + [f"{i}. {cellule(q, 400)}" for i, q in enumerate(analyse.avis.questions, 1)] + [""]
        if not (analyse.avis.points_forts or analyse.avis.conseils or analyse.avis.questions):
            lignes += ["Aucune remarque utilisable. Essaie un modèle plus grand.", ""]

    if analyse.masques:
        detail = ", ".join(f"{nom} ({n})" for nom, n in analyse.masques.items())
        lignes += ["---", "", f"Masqué avant l'envoi au modèle : {detail}.", ""]

    return "\n".join(lignes)
