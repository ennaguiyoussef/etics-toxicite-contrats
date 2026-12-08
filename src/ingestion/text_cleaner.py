"""
Nettoie le texte en gardant les marqueurs [[PAGE n]].

Responsable : Youssef · Tâche 6 (board Trello)
"""

import re
from collections import Counter

_MAX_HEADER_LINE_LENGTH = 100
_HYPHEN_BREAK_RE = re.compile(
    r"([A-Za-zÀ-ÖØ-öø-ÿ])[-‐‑]\s*\n\s*([a-zà-öø-ÿ])"
)
_PAGE_LABEL_RE = re.compile(r"^page\s+\d+(?:\s*/\s*\d+)?$", re.IGNORECASE)
_DIGITS_RE = re.compile(r"^\d{1,4}$")


def _normalize_line(line: str) -> str:
    """Remplace les espaces insécables et compresse les espaces horizontaux."""
    return re.sub(r"[ \t]+", " ", line.replace("\u00a0", " ")).strip()


def detect_repeated_lines(pages: list[tuple[int, str]]) -> set[str]:
    """Identifie les lignes d'en-tête ou de pied de page répétées sur plusieurs pages."""
    num_pages = len(pages)
    if num_pages < 3:
        return set()

    threshold = max(3, int(num_pages * 0.25))
    page_counts: Counter[str] = Counter()

    for _, raw_text in pages:
        normalized_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
        seen_on_page = {
            _normalize_line(line)
            for line in normalized_text.split("\n")
        }
        for line in seen_on_page:
            if line and len(line) <= _MAX_HEADER_LINE_LENGTH:
                page_counts[line] += 1

    return {line for line, count in page_counts.items() if count >= threshold}


def _is_page_number_line(line: str, page_number: int) -> bool:
    """Détecte les numéros de page isolés (ex. 'Page 4 / 42' ou numéro imprimé proche)."""
    stripped = line.strip()
    if not stripped:
        return False

    if _PAGE_LABEL_RE.match(stripped):
        return True

    if _DIGITS_RE.match(stripped) and abs(int(stripped) - page_number) <= 3:
        return True

    return False


def clean_page_text(
    text: str,
    page_number: int,
    repeated_lines: set[str] | None = None,
) -> str:
    """Nettoie le texte d'une page tout en préservant fidèlement le contenu des clauses."""
    repeated = repeated_lines or set()
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")

    kept_lines: list[str] = []
    for raw_line in normalized.split("\n"):
        cleaned_line = re.sub(r"[ \t]+", " ", raw_line).strip()
        if cleaned_line in repeated:
            continue
        if _is_page_number_line(cleaned_line, page_number):
            continue
        kept_lines.append(cleaned_line)

    joined = "\n".join(kept_lines)
    joined = _HYPHEN_BREAK_RE.sub(r"\1\2", joined)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def clean_pages(pages: list[tuple[int, str]]) -> str:
    """Nettoie toutes les pages et insère les marqueurs [[PAGE n]]."""
    if not pages:
        return ""

    repeated = detect_repeated_lines(pages)
    blocks: list[str] = []

    for page_number, raw_text in pages:
        body = clean_page_text(raw_text, page_number, repeated)
        if body:
            blocks.append(f"[[PAGE {page_number}]]\n{body}")
        else:
            blocks.append(f"[[PAGE {page_number}]]")

    return "\n\n".join(blocks)
