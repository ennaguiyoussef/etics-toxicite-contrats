"""Etape 2 : appel du LLM pour extraire metadonnees + clauses. A IMPLEMENTER (responsable P2).

Contrat d'interface (ne pas changer sans prevenir l'equipe) :
    extract_contract(text, contract_id) -> ExtractedContract
Le module ne parle JAMAIS a Oracle : il retourne un objet Pydantic, c'est tout.
"""
from pathlib import Path

from src.structuration.schemas import ExtractedContract

PROMPT_DIR = Path(__file__).parent / "prompts"


def load_prompt(name: str = "expert_juridique_v1.txt") -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def extract_contract(text: str, contract_id: str) -> ExtractedContract:
    raise NotImplementedError(
        "Appeler le LLM avec load_prompt(), forcer une sortie JSON conforme a ExtractedContract, "
        "relancer en cas d'echec de validation Pydantic."
    )
