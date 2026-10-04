"""Etape 1 : PDF -> fichier .txt propre dans data/staging/text/."""
from pathlib import Path

from config.settings import settings
from src.ingestion.pdf_extractor import extract_pages, is_scanned
from src.ingestion.text_cleaner import clean_pages


def ingest_pdf(pdf_path: Path, out_dir: Path | None = None) -> Path:
    pdf_path = Path(pdf_path)
    pages = extract_pages(pdf_path)
    if is_scanned(pages):
        from src.ingestion.ocr import ocr_pages
        pages = ocr_pages(pdf_path)
    text = clean_pages(pages)

    out_dir = Path(out_dir or settings.staging_text_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{pdf_path.stem}.txt"
    out_path.write_text(text, encoding="utf-8")
    return out_path
