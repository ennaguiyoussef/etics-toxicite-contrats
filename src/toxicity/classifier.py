"""Etape 3 : classification des clauses. classify_clause est A IMPLEMENTER (responsable P3)."""
from typing import Callable

from src.toxicity.schemas import ToxicityVerdict


def classify_clause(clause: dict) -> ToxicityVerdict:
    """clause = ligne de CLAUSES (id_clause, article_reference, categorie, texte_original)."""
    raise NotImplementedError("Appeler le LLM avec criteria_prompt_block() et parser un ToxicityVerdict.")


def analyze_pending(classify: Callable[[dict], ToxicityVerdict] = classify_clause,
                    model: str = "", prompt_version: str = "v1", batch_size: int = 10) -> int:
    """Analyse toutes les clauses sans analyse et INSERE les resultats. Retourne le nombre traite."""
    from src.database.analysis_repository import insert_analysis
    from src.database.clause_repository import get_clauses_without_analysis

    total = 0
    while True:
        batch = get_clauses_without_analysis(batch_size)
        if not batch:
            return total
        for clause in batch:
            verdict = classify(clause)
            insert_analysis(
                id_clause=clause["id_clause"],
                toxique=verdict.toxique,
                categorie_toxicite=verdict.categorie_toxicite.value if verdict.categorie_toxicite else None,
                raison=verdict.raison,
                modele=model,
                version_prompt=prompt_version,
            )
            total += 1
