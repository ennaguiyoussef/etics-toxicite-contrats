
import pytest
from pydantic import ValidationError

from src.structuration.schemas import (
    CPExtracted,
    SectionExtracted,
    ClauseExtracted,
    ClauseTheme,
)

from src.structuration import doc_type


# =====================================================
# Tâche 2 : Tests des schémas Pydantic
# =====================================================

def test_cp_extracted_valid():
    cp = CPExtracted(
        assureur="AXA",
        produit="Assurance habitation",
        reference_cg="CG-2026",
        version_cg="V1",
        garanties=["Incendie", "Dégâts des eaux"],
        options=["Protection juridique"],
    )

    assert cp.assureur == "AXA"
    assert cp.produit == "Assurance habitation"
    assert len(cp.garanties) == 2
    assert len(cp.options) == 1


def test_section_extracted_valid():
    section = SectionExtracted(
        titre="Garanties principales",
        niveau=1,
        ordre=1,
        page_debut=2,
        page_fin=5,
        sous_sections=[
            SectionExtracted(
                titre="Incendie",
                niveau=2,
                ordre=1,
                page_debut=3,
                page_fin=4,
            )
        ],
    )

    assert section.titre == "Garanties principales"
    assert len(section.sous_sections) == 1
    assert section.sous_sections[0].titre == "Incendie"


def test_clause_extracted_valid():
    clause = ClauseExtracted(
        reference="Article 1",
        texte="L'assureur couvre les dégâts des eaux.",
        theme="garanties",
        ordre=1,
    )

    assert clause.reference == "Article 1"
    assert clause.theme == ClauseTheme.GARANTIES


def test_clause_invalid_theme():
    with pytest.raises(ValidationError):
        ClauseExtracted(
            reference="Article 1",
            texte="Clause de test",
            theme="theme_inconnu",
            ordre=1,
        )


def test_section_invalid_pages():
    with pytest.raises(ValidationError):
        SectionExtracted(
            titre="Section test",
            niveau=1,
            ordre=1,
            page_debut=10,
            page_fin=5,
        )


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        CPExtracted(
            assureur="AXA",
            produit="Habitation",
            reference_cg="CG-2026",
            version_cg="V1",
            garanties=[],
            options=[],
            nom_assure="Ahmed",
        )


def test_all_clause_themes_are_valid():
    themes = [
        "garanties",
        "exclusions",
        "resiliation",
        "franchise",
        "obligations",
        "indemnisation",
        "delai_de_carence",
        "autre",
    ]

    for theme in themes:
        clause = ClauseExtracted(
            reference="Article 1",
            texte="Texte de test",
            theme=theme,
            ordre=1,
        )
        assert clause.theme.value == theme


# =====================================================
# Tâche 3 : Tests de classification des documents
# =====================================================

@pytest.mark.parametrize(
    "type_document",
    ["CP", "CG", "AVENANT", "ANNEXE", "NOTICE"],
)
def test_document_type_valid(type_document, monkeypatch):

    resultat_attendu = doc_type.DocumentTypeResult(
        type_document=type_document,
        confiance=0.95,
    )

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            assert schema == doc_type.DocumentTypeResult
            return resultat_attendu

    monkeypatch.setattr(
        doc_type,
        "LLMClient",
        FakeLLMClient,
    )

    resultat = doc_type.detect_document_type(
        "Texte de test du document.",
        type_attendu=type_document,
    )

    assert resultat["type_document"] == type_document
    assert resultat["confiance"] == 0.95


def test_document_type_low_confidence(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return doc_type.DocumentTypeResult(
                type_document="CP",
                confiance=0.50,
            )

    monkeypatch.setattr(
        doc_type,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        doc_type.DocumentTypeError,
        match="incertaine",
    ):
        doc_type.detect_document_type("Texte de test.")


def test_document_type_unexpected(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return doc_type.DocumentTypeResult(
                type_document="CG",
                confiance=0.95,
            )

    monkeypatch.setattr(
        doc_type,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        doc_type.DocumentTypeError,
        match="inattendu",
    ):
        doc_type.detect_document_type(
            "Texte de test.",
            type_attendu="CP",
        )


def test_document_type_llm_failure(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return None

    monkeypatch.setattr(
        doc_type,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        doc_type.DocumentTypeError,
        match="Échec",
    ):
        doc_type.detect_document_type("Texte de test.")


def test_document_type_empty_text():

    with pytest.raises(
        doc_type.DocumentTypeError,
        match="vide",
    ):
        doc_type.detect_document_type("   ")


def test_document_type_invalid_expected_type():

    with pytest.raises(
        doc_type.DocumentTypeError,
        match="invalide",
    ):
        doc_type.detect_document_type(
            "Texte de test.",
            type_attendu="FACTURE",
        )
