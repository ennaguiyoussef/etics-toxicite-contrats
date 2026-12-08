"""
Étape 1 : PDF → texte propre + hash.

Responsable : Youssef · Tâche 6 (board Trello)
"""

from pathlib import Path

from src.ingestion.fingerprint import compute_file_hash
from src.ingestion.pdf_extractor import extract_pages
from src.ingestion.text_cleaner import clean_pages


def ingest_pdf(pdf_path: str | Path) -> dict[str, str]:
    """Extrait le texte nettoyé (avec marqueurs [[PAGE n]]) et le SHA-256 d'un PDF."""
    hash_contenu = compute_file_hash(pdf_path)
    pages = extract_pages(pdf_path)
    texte = clean_pages(pages)
    return {
        "texte": texte,
        "hash_contenu": hash_contenu,
    }
