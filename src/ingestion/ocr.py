"""OCR pour les PDF scannes (OPTIONNEL : seulement si le corpus en contient)."""
from pathlib import Path


def ocr_pages(pdf_path: Path) -> list[str]:
    raise NotImplementedError("OCR a implementer (Tesseract ou EasyOCR) si des scans sont detectes.")
