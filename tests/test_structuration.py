
import pytest
from pydantic import ValidationError

from src.structuration.schemas import (
    CPExtracted,
    SectionExtracted,
    ClauseExtracted,
    ClauseTheme,
)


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
