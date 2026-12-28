"""Mesure l'outil sur trois candidatures inventées, dont les réponses ont été écrites à la main.

python evaluation/evaluer.py                     comparaison des compétences (sans IA)
python evaluation/evaluer.py --modele qwen2.5:3b  ajoute la mesure du modèle, sur cet ordinateur
"""

import argparse
import json
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))

from agent_cv.analyse import analyser  # noqa: E402
from agent_cv.competences import comparer  # noqa: E402
from agent_cv.lecture import lire_document  # noqa: E402

CAS = json.loads((ICI / "cas" / "attendu.json").read_text(encoding="utf-8"))


def textes(cas: dict) -> tuple[str, str]:
    return tuple(lire_document(ICI / "cas" / cas[nom]).texte for nom in ("cv", "offre"))


def evaluer_competences() -> tuple[int, int, list[str]]:
    """Compte les compétences dont le statut ET l'importance sont corrects."""
    justes, total, erreurs = 0, 0, []

    for nom, cas in CAS.items():
        obtenu = {r.nom: (r.statut, r.importance) for r in comparer(*textes(cas))}
        attendu = {c: (s, "souhaitée" if c in cas["souhaitees"] else "requise") for c, s in cas["statuts"].items()}

        for competence in attendu.keys() | obtenu.keys():  # une compétence trouvée à tort compte comme une erreur
            total += 1
            if attendu.get(competence) == obtenu.get(competence):
                justes += 1
            else:
                erreurs.append(f"{nom} / {competence} : attendu {attendu.get(competence)}, obtenu {obtenu.get(competence)}")

    return justes, total, erreurs


def evaluer_modele(modele: str, repetitions: int = 2) -> dict:
    """Mesure le format, la durée et la part des remarques dont la citation existe dans le CV."""
    mesure = {"modele": modele, "essais": 0, "reponses": 0, "remarques": 0, "prouvees": 0, "conseils": 0, "questions": 0, "secondes": 0.0}

    for _ in range(repetitions):
        for cas in CAS.values():
            cv, offre = textes(cas)
            debut = time.perf_counter()
            analyse = analyser(cv, offre, modele)
            mesure["secondes"] += time.perf_counter() - debut
            mesure["essais"] += 1
            if analyse.avis is None:
                print("  ", *analyse.avertissements)
                continue
            mesure["reponses"] += 1
            mesure["prouvees"] += len(analyse.avis.points_forts)
            mesure["remarques"] += len(analyse.avis.points_forts) + len(analyse.ecartes)
            mesure["conseils"] += len(analyse.avis.conseils)
            mesure["questions"] += len(analyse.avis.questions)

    mesure["secondes"] = round(mesure["secondes"] / mesure["essais"], 1)
    return mesure


if __name__ == "__main__":
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--modele")
    options = parseur.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    justes, total, erreurs = evaluer_competences()
    print(f"Compétences : {justes} statuts corrects sur {total}")
    print(*(f"  {e}" for e in erreurs), sep="\n", end="\n" if erreurs else "")

    if options.modele:
        m = evaluer_modele(options.modele)
        print(f"Modèle {m['modele']} : {m['reponses']} réponses au bon format sur {m['essais']}, {m['secondes']} s en moyenne")
        print(f"  {m['prouvees']} points forts prouvés sur {m['remarques']}, {m['conseils']} conseils, {m['questions']} questions")
        fichier = ICI / "resultats" / (modele_fichier := options.modele.replace(":", "_").replace("/", "_") + ".json")
        fichier.parent.mkdir(exist_ok=True)
        fichier.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  Mesures enregistrées dans evaluation/resultats/{modele_fichier}")
