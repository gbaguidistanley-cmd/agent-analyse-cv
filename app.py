"""Interface web locale. Lancement : streamlit run app.py"""

import tempfile
from pathlib import Path

import ollama
import streamlit as st

from agent_cv.analyse import analyser
from agent_cv.competences import ABSENTE
from agent_cv.lecture import lire_document
from agent_cv.modele import MODELE
from agent_cv.rapport import SYMBOLES, rediger

EXEMPLES = Path(__file__).parent / "exemples"


def modeles_installes() -> list[str]:
    try:
        return [m.model for m in ollama.Client(timeout=3).list().models]
    except Exception:
        return []  # Ollama n'est pas lancé : la comparaison sans IA reste possible


def lire_envoi(fichier) -> tuple[str, list[str]]:
    # Le fichier est écrit dans un dossier temporaire, effacé dès la lecture terminée
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / ("cv" + Path(fichier.name).suffix)
        chemin.write_bytes(fichier.getvalue())
        document = lire_document(chemin)
    return document.texte, document.avertissements


st.set_page_config(page_title="CV et offre", page_icon="📄", layout="wide")
st.title("Mon CV répond-il à cette offre ?")
st.caption("Tout reste sur cet ordinateur : le CV n'est envoyé à aucun site.")

gauche, droite = st.columns(2)
with gauche:
    fichier = st.file_uploader("Ton CV", type=["pdf", "txt", "md"])
    exemple = st.checkbox("Utiliser l'exemple (personne inventée)", value=fichier is None)
with droite:
    texte_exemple = (EXEMPLES / "offre_exemple.txt").read_text(encoding="utf-8")
    offre = st.text_area("Texte de l'offre", value=texte_exemple if exemple else "", height=220)

installes = modeles_installes()
if installes:
    avec_ia = st.toggle("Ajouter l'avis d'un modèle local", value=False)
    modele = st.selectbox("Modèle", installes, index=installes.index(MODELE) if MODELE in installes else 0) if avec_ia else None
else:
    modele = None
    st.info("Ollama n'est pas lancé : la comparaison des compétences fonctionne, sans l'avis du modèle.")

if st.button("Comparer", type="primary"):
    try:
        if fichier and not exemple:
            cv, avertissements = lire_envoi(fichier)
        else:
            document = lire_document(EXEMPLES / "cv_exemple.pdf")
            cv, avertissements = document.texte, document.avertissements
        with st.spinner("Analyse en cours"):
            analyse = analyser(cv, offre, modele)
    except (ValueError, RuntimeError) as erreur:
        st.error(str(erreur))
        st.stop()

    analyse.avertissements = avertissements + analyse.avertissements
    for avertissement in analyse.avertissements:
        st.warning(avertissement)

    if analyse.resultats:
        requises = [r for r in analyse.resultats if r.importance == "requise"]
        a, b, c = st.columns(3)
        a.metric("Couverture", f"{analyse.couverture} %", help="Part des compétences demandées présentes dans le CV. Une compétence requise compte double.")
        b.metric("Requises trouvées", f"{sum(r.statut != ABSENTE for r in requises)} sur {len(requises)}")
        c.metric("À préparer", len(analyse.manquantes))

        st.dataframe(
            [{"Compétence": r.nom, "Dans l'offre": r.importance, "Dans le CV": SYMBOLES[r.statut], "Preuve": r.preuve} for r in analyse.resultats],
            width="stretch", hide_index=True, height=36 * (len(analyse.resultats) + 1),
        )

    if analyse.avis:
        st.subheader("Avis du modèle, à relire")
        if analyse.ecartes:
            st.caption(f"{len(analyse.ecartes)} remarque(s) écartée(s) : la phrase citée n'existe pas dans le CV.")
        for point in analyse.avis.points_forts:
            st.markdown(f"**{point.constat}**")
            st.text(f"« {point.citation} »")
        for titre, textes in (("Conseils", analyse.avis.conseils), ("Questions possibles", analyse.avis.questions)):
            if textes:
                st.markdown(f"**{titre}**")
                for texte in textes:
                    st.text(f"• {texte}")

    st.download_button("Télécharger le rapport", rediger(analyse), file_name="rapport.md", mime="text/markdown")
