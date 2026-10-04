"""Surveille data/raw/pdf/ et lance run_pipeline sur chaque nouveau PDF.
Version minimale (polling). P4 peut la remplacer par un graphe LangGraph appelant run_pipeline.
"""
import time

from config.settings import settings
from src.orchestration.workflow import run_pipeline


def watch(poll_seconds: int = 5) -> None:
    seen: set[str] = set()
    while True:
        for pdf in sorted(settings.raw_pdf_dir.glob("*.pdf")):
            if pdf.name not in seen:
                seen.add(pdf.name)
                print(run_pipeline(pdf))
        time.sleep(poll_seconds)


if __name__ == "__main__":
    watch()
