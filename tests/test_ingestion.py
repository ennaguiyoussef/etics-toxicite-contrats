"""
Tests du nettoyage, des pages et du hash.

Responsable : Youssef · Tâche 6 (board Trello)
"""

import re
from pathlib import Path

import pdfplumber
import pytest

from src.ingestion import fingerprint, ingest
from src.ingestion.fingerprint import compute_file_hash
from src.ingestion.ingest import ingest_pdf
from src.ingestion.pdf_extractor import ScannedPDFError, extract_pages
from src.ingestion.text_cleaner import clean_page_text, clean_pages, detect_repeated_lines
from src.structuration import validator

SANLAM_PDF = (
    Path(__file__).resolve().parent.parent / "data" / "raw" / "pdf" / "CG_SANLAM_AUTO.pdf"
)
HASH_SANLAM = "f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93"


# ---------------------------------------------------------------------------
# Helpers de test pour simuler pdfplumber
# ---------------------------------------------------------------------------

class _FakeCrop:
    def __init__(self, text: str):
        self._text = text

    def extract_text(self) -> str:
        return self._text


class _FakePage:
    def __init__(
        self,
        page_number: int,
        text: str = "",
        words: list[dict] | None = None,
        left_text: str = "",
        right_text: str = "",
        width: float = 600.0,
        height: float = 840.0,
    ):
        self.page_number = page_number
        self._text = text
        self._words = words or []
        self._left_text = left_text
        self._right_text = right_text
        self.width = width
        self.height = height

    def extract_words(self) -> list[dict]:
        return self._words

    def extract_text(self) -> str:
        return self._text

    def crop(self, bbox: tuple[float, float, float, float]) -> _FakeCrop:
        x0, _, x1, _ = bbox
        if x1 <= self.width / 2.0 + 1:
            return _FakeCrop(self._left_text)
        return _FakeCrop(self._right_text)


class _FakePDF:
    def __init__(self, pages: list[_FakePage]):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


# ---------------------------------------------------------------------------
# Tests unitaires : fingerprint.py
# ---------------------------------------------------------------------------

def test_compute_file_hash_identique_et_different(tmp_path):
    pdf_a = tmp_path / "a.pdf"
    pdf_b = tmp_path / "b.pdf"
    pdf_c = tmp_path / "c.pdf"
    pdf_a.write_bytes(b"%PDF-1.4\ncontenu identique")
    pdf_b.write_bytes(b"%PDF-1.4\ncontenu identique")
    pdf_c.write_bytes(b"%PDF-1.4\nautre contenu")

    hash_a = compute_file_hash(pdf_a)
    assert hash_a == compute_file_hash(pdf_b)
    assert len(hash_a) == 64
    assert hash_a == hash_a.lower()
    assert hash_a != compute_file_hash(pdf_c)


def test_compute_file_hash_erreurs(tmp_path):
    with pytest.raises(FileNotFoundError):
        compute_file_hash(tmp_path / "inexistant.pdf")

    vide = tmp_path / "vide.pdf"
    vide.write_bytes(b"")
    with pytest.raises(ValueError):
        compute_file_hash(vide)


# ---------------------------------------------------------------------------
# Tests unitaires : pdf_extractor.py
# ---------------------------------------------------------------------------

def test_extract_pages_detecte_pdf_scanne(tmp_path, monkeypatch):
    fake_file = tmp_path / "scan.pdf"
    fake_file.write_bytes(b"%PDF-1.4\nfake")

    fake_pdf = _FakePDF([
        _FakePage(1, text="   "),
        _FakePage(2, text="AB"),
    ])
    monkeypatch.setattr(pdfplumber, "open", lambda _: fake_pdf)

    with pytest.raises(ScannedPDFError):
        extract_pages(fake_file)


def test_extract_pages_deux_colonnes_separees(tmp_path, monkeypatch):
    fake_file = tmp_path / "two_cols.pdf"
    fake_file.write_bytes(b"%PDF-1.4\nfake")

    left_words = [{"text": f"g{i}", "x0": 40.0, "x1": 120.0} for i in range(25)]
    right_words = [{"text": f"d{i}", "x0": 340.0, "x1": 420.0} for i in range(25)]
    page = _FakePage(
        page_number=1,
        words=left_words + right_words,
        left_text="Colonne gauche ligne 1\nColonne gauche ligne 2",
        right_text="Colonne droite ligne 1\nColonne droite ligne 2",
    )
    monkeypatch.setattr(pdfplumber, "open", lambda _: _FakePDF([page]))

    pages = extract_pages(fake_file)
    assert len(pages) == 1
    num, texte = pages[0]
    assert num == 1
    assert texte.index("Colonne gauche ligne 2") < texte.index("Colonne droite ligne 1")


# ---------------------------------------------------------------------------
# Tests unitaires : text_cleaner.py
# ---------------------------------------------------------------------------

def test_clean_pages_supprime_entetes_et_numeros_et_recolle_mots():
    pages = [
        (1, "Conditions Générales – Test\nArticle 1 : responsa-\nbilité civile.\n2"),
        (2, "Conditions Générales – Test\nTexte de suite avec montant 1000.\nPage 2 / 3"),
        (3, "Début de phrase\nConditions Générales – Test\nfin de phrase.\n4"),
    ]

    repeated = detect_repeated_lines(pages)
    assert "Conditions Générales – Test" in repeated

    resultat = clean_pages(pages)
    assert "Conditions Générales – Test" not in resultat
    assert "responsabilité civile." in resultat
    assert "1000" in resultat
    assert "Page 2 / 3" not in resultat
    assert "\n2\n" not in resultat
    assert not resultat.endswith("\n4")

    assert validator._extraire_numeros_pages(resultat) == [1, 2, 3]
    marqueurs = [int(m.group(1)) for m in re.finditer(r"\[\[PAGE\s+(\d+)\]\]", resultat)]
    assert marqueurs == [1, 2, 3]


def test_clean_page_text_garde_les_majuscules_apres_tiret():
    texte = "Conditions Générales – Assur’Auto\nSous-\nSections"
    propre = clean_page_text(texte, 1, repeated_lines=set())
    assert "Sous-\nSections" in propre


# ---------------------------------------------------------------------------
# Tests unitaires : ingest.py
# ---------------------------------------------------------------------------

def test_ingest_pdf_retourne_texte_et_hash(tmp_path, monkeypatch):
    fake_file = tmp_path / "contrat.pdf"
    fake_file.write_bytes(b"%PDF-1.4\ncontenu test")

    monkeypatch.setattr(
        ingest,
        "extract_pages",
        lambda _: [(1, "Texte page un"), (2, "Texte page deux")],
    )

    res = ingest_pdf(fake_file)
    assert res["hash_contenu"] == fingerprint.compute_file_hash(fake_file)
    assert "[[PAGE 1]]" in res["texte"]
    assert "[[PAGE 2]]" in res["texte"]
    assert "Texte page un" in res["texte"]


# ---------------------------------------------------------------------------
# Tests d'intégration sur la vraie CG Sanlam (si présente localement)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not SANLAM_PDF.is_file(), reason="PDF réel CG_SANLAM_AUTO.pdf absent")
def test_sanlam_reel_ingestion_complete():
    res = ingest_pdf(SANLAM_PDF)

    assert res["hash_contenu"] == HASH_SANLAM
    assert "Conditions Générales – Assur’Auto" not in res["texte"]

    assert validator._extraire_numeros_pages(res["texte"]) == list(range(1, 43))
    marqueurs = list(re.finditer(r"\[\[PAGE\s+(\d+)\]\]", res["texte"]))
    assert [int(m.group(1)) for m in marqueurs] == list(range(1, 43))

    pages = {
        int(m.group(1)): res["texte"][
            m.end() : (marqueurs[i + 1].start() if i + 1 < len(marqueurs) else len(res["texte"]))
        ]
        for i, m in enumerate(marqueurs)
    }

    page3 = pages[3]
    assert "responsabilité" in page3

    page10 = pages[10]
    assert "d’indemnité" in page10
    pos_rachat = page10.index("e. Rachat de la vétusté")
    pos_phrase = page10.index("La Compagnie s’engage moyennant surprime")
    pos_valeur = page10.index("h. Valeur majorée")
    assert pos_rachat < pos_phrase < pos_valeur

    clauses_reelles = [
        (
            "La Compagnie couvre la responsabilité civile susceptible d’être engagée "
            "en raison des dommages corporels ou matériels causés à des tiers par le véhicule Assuré."
        ),
        (
            "A défaut de paiement d’une prime ou d’une fraction de prime dans les dix (10) jours "
            "de son échéance et indépendamment du droit pour La Compagnie de poursuivre l’exécution "
            "du contrat en justice, celle-ci peut suspendre la garantie vingt (20) jours après la "
            "mise en demeure de l’Assuré."
        ),
        (
            "Sous peine de déchéance, l’Assuré doit, sauf cas fortuit ou de force majeure, déclarer "
            "à La Compagnie dès qu’il en a eu connaissance et au plus tard dans les cinq (5) jours "
            "de sa survenance, tout sinistre de nature à entraîner la garantie de ce dernier."
        ),
    ]
    for clause in clauses_reelles:
        assert validator._texte_present(clause, res["texte"])
