"""Enchainement des etapes 1 -> 2 -> 3. Fonctionne SANS LangGraph : LangGraph (P4) ne fera
que declencher cette fonction. L'orchestration decide quoi lancer, elle ne transforme pas la donnee.
"""
from pathlib import Path

from src.ingestion.ingest import ingest_pdf
from src.structuration.extractor import extract_contract
from src.structuration.validator import validate_facts


def run_pipeline(pdf_path: Path) -> dict:
    from src.database.clause_repository import upsert_clauses
    from src.database.contract_repository import upsert_contract
    from src.toxicity.classifier import analyze_pending

    pdf_path = Path(pdf_path)
    txt_path = ingest_pdf(pdf_path)                                   # Etape 1
    text = txt_path.read_text(encoding="utf-8")

    extracted = extract_contract(text, contract_id=pdf_path.stem)     # Etape 2 (LLM + Pydantic)
    issues = validate_facts(extracted, text)                          # controles factuels
    if issues:
        return {"contrat": pdf_path.stem, "statut": "rejete", "problemes": issues}

    upsert_contract(extracted.contrat.model_dump())                   # Oracle (module database)
    upsert_clauses(extracted.contrat.id_contrat, [c.model_dump() for c in extracted.clauses])

    nb = analyze_pending()                                            # Etape 3
    return {"contrat": pdf_path.stem, "statut": "ok", "clauses": len(extracted.clauses), "analyses": nb}
