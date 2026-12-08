"""
Texte d'un PDF page par page ; détection des scans.

Responsable : Youssef · Tâche 6 (board Trello)
"""

from pathlib import Path

import pdfplumber

MIN_TOTAL_CHARS = 30
MIN_CHARS_PER_PAGE = 30
_COLUMN_GUTTER = 2.0


class PDFExtractionError(ValueError):
    """Erreur levée lorsqu'un PDF ne peut pas être extrait."""


class ScannedPDFError(PDFExtractionError):
    """Erreur levée lorsqu'un PDF semble scanné ou sans texte extractible."""


def _is_two_columns(page, words: list[dict]) -> bool:
    """Détecte si la page suit une mise en page à deux colonnes."""
    if len(words) < 40:
        return False

    mid = page.width / 2.0
    left = [w for w in words if w["x1"] <= mid + _COLUMN_GUTTER]
    right = [w for w in words if w["x0"] >= mid - _COLUMN_GUTTER]
    cross = [w for w in words if w["x0"] < mid - _COLUMN_GUTTER and w["x1"] > mid + _COLUMN_GUTTER]

    total = len(words)
    return (
        len(left) / total >= 0.25
        and len(right) / total >= 0.25
        and len(cross) / total <= 0.02
    )


def _extract_page_text(page) -> str:
    """Extrait le texte d'une page en séparant les deux colonnes si nécessaire."""
    words = page.extract_words()
    if _is_two_columns(page, words):
        mid = page.width / 2.0
        left_text = page.crop((0, 0, mid, page.height)).extract_text() or ""
        right_text = page.crop((mid, 0, page.width, page.height)).extract_text() or ""
        parts = [part for part in (left_text, right_text) if part.strip()]
        return "\n".join(parts)

    return page.extract_text() or ""


def extract_pages(pdf_path: str | Path) -> list[tuple[int, str]]:
    """Extrait le texte brut d'un PDF sous forme de couples (page_number, texte)."""
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    with pdfplumber.open(path) as pdf:
        if not pdf.pages:
            raise PDFExtractionError("Le PDF ne contient aucune page.")

        pages = [(page.page_number, _extract_page_text(page)) for page in pdf.pages]

    total_chars = sum(len("".join(texte.split())) for _, texte in pages)
    avg_chars = total_chars / len(pages)

    if total_chars < MIN_TOTAL_CHARS or (len(pages) >= 2 and avg_chars < MIN_CHARS_PER_PAGE):
        raise ScannedPDFError(
            "PDF scanné ou sans texte extractible détecté (OCR hors MVP)."
        )

    return pages
