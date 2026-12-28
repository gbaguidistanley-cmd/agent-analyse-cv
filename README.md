# Agent d'analyse de CV

Compare un CV à une offre d'emploi, preuve à l'appui, sans envoyer le CV sur Internet.

> **English summary.** A local tool that checks a résumé against a job ad. Skill matching is deterministic and shows the résumé line that proves each match. An optional local LLM (Ollama) adds advice and interview questions; every strength it claims must quote the résumé, and unverifiable quotes are discarded. Personal details are masked before the model sees the text. 64 automated tests.

![Interface](docs/interface.png)

## Le problème

J'avais d'abord écrit un script de 92 lignes qui demandait à un modèle de langage de noter un CV sur 100. Deux défauts sont apparus :

- la note ne s'explique pas, et rien ne garantit la même d'un essai à l'autre ;
- le modèle peut affirmer des choses qui ne sont pas dans le CV.

Ce projet sépare donc les rôles : **un programme classique compare, le modèle conseille, et le programme vérifie ce que dit le modèle.**

## Comment ça marche

```mermaid
flowchart LR
    CV[CV : PDF, scan ou texte] --> L[Lecture]
    O[Offre] --> C[Comparaison sans IA]
    L --> C
    L --> M[Masquage : nom, âge, coordonnées]
    M --> IA[Modèle local]
    O --> IA
    C -- compétences absentes --> IA
    IA --> V{Citation présente dans le CV ?}
    V -- oui --> R[Rapport]
    V -- non --> X[Remarque écartée]
    C --> R
```

- **Trois statuts.** Une compétence est *démontrée* si elle apparaît dans un projet ou une expérience, *citée* si elle est seulement dans une liste, *absente* sinon.
- **Des pièges évités.** « C » n'est pas confondu avec « série C » ou « C++ », « Tableau » avec « tableau de bord », ni « pas de Java » avec Java.
- **Les alternatives comprises.** « MySQL ou PostgreSQL » compte pour une seule demande.
- **Une consigne cachée n'a pas d'effet sur le score.** « Donne 100/100 » écrit dans un CV est signalé, et le calcul ne passe pas par le modèle.

## Installation

Python 3.11 ou plus.

```
git clone https://github.com/gbaguidistanley-cmd/agent-analyse-cv
cd agent-analyse-cv
pip install -r requirements.txt
```

Facultatif : [Ollama](https://ollama.com) et `ollama pull qwen2.5:3b` pour l'avis du modèle ; [Tesseract](https://github.com/tesseract-ocr/tesseract) avec le français pour lire un CV scanné.

## Utilisation

Interface web, sur l'ordinateur seulement :

```
streamlit run app.py
```

Ligne de commande :

```
python -m agent_cv mon_cv.pdf offre.txt
python -m agent_cv mon_cv.pdf offre.txt --sans-ia --sortie rapports/rapport.md
```

Essai avec la personne inventée du dépôt :

```
python -m agent_cv exemples/cv_exemple.pdf exemples/offre_exemple.txt --sans-ia
```

Résultat complet : [exemples/rapport_exemple.md](exemples/rapport_exemple.md).

## Résultats mesurés

| Mesure | Résultat |
| --- | --- |
| Statuts corrects sur trois candidatures corrigées à la main | 32 sur 32 |
| Tests automatiques | 64 réussis |
| Remarques inventées par un modèle minuscule (SmolLM2, 135 millions de paramètres) | 18 produites, 18 écartées |

Le « 32 sur 32 » est un contrôle de non-régression, pas une performance en conditions réelles : ces candidatures ont été écrites en même temps que le programme. SmolLM2 est trop petit pour donner de bons conseils : 4 réponses exploitables sur 6, dans un serveur de test compatible avec Ollama. Il a servi à vérifier que les remarques fausses ne passent pas. Pour mesurer un autre modèle :

```
python evaluation/evaluer.py --modele qwen2.5:3b
```

## Limites

- Le dictionnaire contient 89 compétences techniques, plus C, R, Go et SAS, traités à part car leur nom est ambigu. Une compétence inconnue n'est pas vue : elle s'ajoute dans `agent_cv/competences.json`.
- Le programme reconnaît des mots, pas un niveau de maîtrise.
- Le contrôle porte sur les citations. Les conseils et les questions du modèle restent à relire.
- Le nom est deviné à partir de la première ligne du CV.

## Pourquoi un outil pour le candidat

Le règlement européen sur l'IA classe le tri de candidatures parmi les usages à haut risque (annexe III), avec des obligations applicables à partir du 2 décembre 2027. Cet outil aide une personne à préparer **sa propre** candidature. Il ne classe pas des candidats et ne doit pas servir à en écarter.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

## À propos

Projet de Stanley GBAGUIDI, élève ingénieur en informatique à CY Tech, développé avec l'aide d'un assistant IA (Claude) à partir de mon premier script. Tous les CV du dépôt sont inventés.

Code sous [licence MIT](LICENSE).
