from src.ingestion.pdf_extractor import is_scanned
from src.ingestion.text_cleaner import clean_pages

PAGES = [
    "ASSUREUR ALPHA - CG 2025 - Page 1/3\nArticle 1\nL'assureur garantit les dommages.\n1",
    "ASSUREUR ALPHA - CG 2025 - Page 2/3\nArticle 2\nLa franchise est de 300 euros\npar sinistre.\n2",
    "ASSUREUR ALPHA - CG 2025 - Page 3/3\nArticle 3\nLe contrat se resilie par lettre recom-\nmandee.\n3",
]


def test_entetes_et_numeros_de_page_supprimes():
    text = clean_pages(PAGES)
    assert "ASSUREUR ALPHA" not in text
    assert "Page 1/3" not in text


def test_articles_conserves():
    text = clean_pages(PAGES)
    for n in (1, 2, 3):
        assert f"Article {n}" in text


def test_cesure_recollee():
    assert "recommandee" in clean_pages(PAGES)


def test_detection_pdf_scanne():
    assert is_scanned(["", "  ", ""])
    assert not is_scanned(["x" * 500, "y" * 500])
