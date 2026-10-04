"""Extraction du texte des PDF (page par page)."""
from pathlib import Path


def extract_pages(pdf_path: Path) -> list[str]:
    import pdfplumber  # import local : les tests n'ont pas besoin de la librairie

    with pdfplumber.open(str(pdf_path)) as pdf:
        return [(page.extract_text() or "") for page in pdf.pages]


def is_scanned(pages: list[str], min_chars_per_page: int = 40) -> bool:
    """Un PDF scanne n'a (presque) pas de texte selectionnable : il faudra de l'OCR."""
    if not pages:
        return True
    avg = sum(len(p.strip()) for p in pages) / len(pages)
    return avg < min_chars_per_page
