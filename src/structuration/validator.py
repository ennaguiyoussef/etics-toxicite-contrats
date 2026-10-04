"""Controles factuels : le schema Pydantic verifie la forme, ce module verifie la verite.

Exemple : une date peut etre valide pour Pydantic mais absente du PDF (hallucination).
"""
import re
from difflib import SequenceMatcher

from src.structuration.schemas import ExtractedContract


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def clause_in_source(clause_text: str, source_text: str, threshold: float = 0.95) -> bool:
    """Vrai si le texte de la clause existe dans la source (exact, sinon quasi-exact).

    Le repli approximatif est plus lent sur de tres longs documents : a optimiser si besoin.
    """
    c, s = _norm(clause_text), _norm(source_text)
    if c in s:
        return True
    matcher = SequenceMatcher(None, c, s, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return matched / max(len(c), 1) >= threshold


def validate_facts(extracted: ExtractedContract, source_text: str) -> list[str]:
    """Retourne la liste des problemes detectes (liste vide = OK)."""
    issues: list[str] = []
    for clause in extracted.clauses:
        if not clause_in_source(clause.texte_original, source_text):
            issues.append(f"{clause.id_clause}: texte absent de la source (hallucination possible)")
    if not extracted.contrat.compagnie_assurance.strip():
        issues.append("compagnie_assurance vide")
    # TODO equipe : verifier que date_effet / numero_police apparaissent bien dans la source.
    return issues
