import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))


class FauxOllama:
    """Remplace Ollama pendant les tests : renvoie des réponses préparées et garde les demandes reçues."""

    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.demandes = []

    def chat(self, **demande):
        self.demandes.append(demande)
        reponse = self.reponses.pop(0)
        if isinstance(reponse, Exception):
            raise reponse
        contenu = reponse if isinstance(reponse, str) else json.dumps(reponse, ensure_ascii=False)
        return {"message": {"content": contenu}}


@pytest.fixture
def faux_ollama():
    return FauxOllama


@pytest.fixture
def exemples():
    return RACINE / "exemples"
