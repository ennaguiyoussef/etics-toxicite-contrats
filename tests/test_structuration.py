import pytest
from pydantic import ValidationError

from src.structuration.schemas import (
    CPExtracted,
    CGIdentityExtracted,
    SectionExtracted,
    ClauseExtracted,
    ClauseTheme,
    StructureExtracted,
)

from src.structuration import doc_type
from src.structuration import privacy
from src.structuration.privacy import remove_personal_data
from src.structuration import extractor

from src.structuration.validator import (
    validate_cp,
    validate_cg_identity,
    validate_structure,
)


# =====================================================
# Fixture : isolation des checkpoints
# =====================================================

@pytest.fixture(autouse=True)
def checkpoints_isoles(tmp_path, monkeypatch):
    """Chaque test écrit ses checkpoints dans un dossier temporaire."""
    monkeypatch.setenv(
        "CG_CHECKPOINT_DIR",
        str(tmp_path / "checkpoints"),
    )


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


# =====================================================
# Tâche 4 : Tests d'extraction du Contrat Particulier
# =====================================================

def test_extract_cp_valid(monkeypatch):

    cp_attendu = CPExtracted(
        assureur="AXA",
        produit="Assurance automobile",
        reference_cg="CG-AUTO-2026",
        version_cg="V1",
        garanties=["Responsabilité civile", "Vol"],
        options=["Protection juridique"],
    )

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            assert schema == CPExtracted
            assert "n'invente aucune information" in prompt.lower()
            assert "Texte anonymisé de test" in prompt
            return cp_attendu

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    resultat = extractor.extract_cp("Texte anonymisé de test")

    assert isinstance(resultat, CPExtracted)
    assert resultat.assureur == "AXA"
    assert resultat.produit == "Assurance automobile"
    assert resultat.garanties == [
        "Responsabilité civile",
        "Vol",
    ]
    assert resultat.options == ["Protection juridique"]


def test_extract_cp_llm_failure(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return None

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        extractor.DocumentExtractionError,
        match="Échec de l'extraction",
    ):
        extractor.extract_cp("Texte anonymisé de test")


def test_extract_cp_empty_text():

    with pytest.raises(
        extractor.DocumentExtractionError,
        match="texte vide",
    ):
        extractor.extract_cp("   ")


@pytest.mark.parametrize(
    "assureur,produit",
    [
        ("   ", "Assurance automobile"),
        ("AXA", "   "),
    ],
)
def test_extract_cp_missing_required_field(
    monkeypatch,
    assureur,
    produit,
):
    from types import SimpleNamespace

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return SimpleNamespace(
                assureur=assureur,
                produit=produit,
            )

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        extractor.DocumentExtractionError,
        match="absent",
    ):
        extractor.extract_cp("Texte anonymisé de test")


# =====================================================
# Tâche 6 : Tests du Validator
# =====================================================

def test_validate_cp_valid():

    cp = CPExtracted(
        assureur="AXA",
        produit="Assurance automobile",
    )

    problemes = validate_cp(
        cp,
        "AXA - Assurance automobile",
    )

    assert problemes == []


def test_validate_cp_detects_fabricated_values():

    cp = CPExtracted(
        assureur="AXA",
        produit="Assurance automobile",
    )

    problemes = validate_cp(
        cp,
        "Document sans ces informations",
    )

    assert len(problemes) == 2


def test_validate_cp_empty_source():

    cp = CPExtracted(
        assureur="AXA",
        produit="Assurance automobile",
    )

    problemes = validate_cp(cp, "")

    assert len(problemes) == 1
    assert "vide" in problemes[0]


def test_validate_structure_valid():

    clause = ClauseExtracted(
        texte="La garantie couvre les dommages materiels.",
        theme=ClauseTheme.GARANTIES,
        ordre=0,
    )

    section = SectionExtracted(
        titre="Garanties",
        ordre=0,
        page_debut=1,
        page_fin=1,
        clauses=[clause],
    )

    source = (
        "[[PAGE 1]] Garanties. "
        "La garantie couvre les dommages materiels."
    )

    problemes = validate_structure([section], source)

    assert problemes == []


def test_validate_structure_detects_fabricated_content():

    clause = ClauseExtracted(
        texte="La garantie couvre les dommages materiels.",
        theme=ClauseTheme.GARANTIES,
        ordre=0,
    )

    section = SectionExtracted(
        titre="Garanties",
        ordre=0,
        page_debut=1,
        page_fin=1,
        clauses=[clause],
    )

    problemes = validate_structure(
        [section],
        "[[PAGE 1]] Texte different.",
    )

    assert len(problemes) == 2


def test_validate_structure_invalid_page():

    section = SectionExtracted(
        titre="Garanties",
        ordre=0,
        page_debut=3,
        page_fin=3,
    )

    problemes = validate_structure(
        [section],
        "[[PAGE 1]] Garanties",
    )

    assert any("absente" in p for p in problemes)


def test_validate_structure_empty_sections():

    problemes = validate_structure(
        [],
        "[[PAGE 1]] Texte du document",
    )

    assert any("Aucune section" in p for p in problemes)


# =====================================================
# Tâche 5 : Tests de découpage et structuration des CG
# =====================================================

def test_decouper_par_pages():

    from src.structuration.extractor import _decouper_par_pages

    texte = (
        "[[PAGE 1]]\nContenu page 1\n"
        "[[PAGE 2]]\nContenu page 2\n"
        "[[PAGE 3]]\nContenu page 3"
    )

    pages = _decouper_par_pages(texte)

    assert len(pages) == 3
    assert pages[0][0] == 1
    assert pages[1][0] == 2
    assert pages[2][0] == 3
    assert "Contenu page 1" in pages[0][1]


def test_creer_chunks_quatre_pages():

    from src.structuration.extractor import _creer_chunks

    pages = [
        (numero, f"Contenu page {numero}")
        for numero in range(1, 6)
    ]

    chunks = _creer_chunks(pages)

    assert len(chunks) == 2
    assert "[[PAGE 1]]" in chunks[0]
    assert "[[PAGE 4]]" in chunks[0]
    assert "[[PAGE 5]]" in chunks[1]
    assert "[[PAGE 5]]" not in chunks[0]


def test_decouper_par_pages_numero_invalide():

    from src.structuration.extractor import (
        _decouper_par_pages,
        DocumentExtractionError,
    )

    texte = (
        "[[PAGE 1]]\nContenu page 1\n"
        "[[PAGE 1]]\nContenu page 2"
    )

    with pytest.raises(DocumentExtractionError):
        _decouper_par_pages(texte)


def test_extract_structure_valid(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            assert "PARTIE 1/1" in prompt
            assert "[[PAGE 1]]" in prompt

            return StructureExtracted(
                sections=[
                    SectionExtracted(
                        titre="Garanties",
                        ordre=0,
                        page_debut=1,
                        page_fin=1,
                        clauses=[
                            ClauseExtracted(
                                texte="La garantie couvre les dommages.",
                                theme=ClauseTheme.GARANTIES,
                                ordre=0,
                            )
                        ],
                    )
                ]
            )

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    resultat = extractor.extract_structure(
        "[[PAGE 1]]\nGaranties\nLa garantie couvre les dommages."
    )

    assert len(resultat) == 1
    assert resultat[0].titre == "Garanties"
    assert len(resultat[0].clauses) == 1


def test_extract_structure_llm_failure(monkeypatch):

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return None

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        extractor.DocumentExtractionError,
        match="Échec de la structuration",
    ):
        extractor.extract_structure(
            "[[PAGE 1]]\nContenu de la CG"
        )


def test_extract_structure_multiple_chunks(monkeypatch):

    appels = []

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            appels.append(prompt)

            numero = len(appels)

            if numero == 1:
                # Premier chunk : aucun contexte injecté.
                assert "aucun texte à extraire" not in prompt
                assert "[[PAGE 1]]" in prompt
                assert "[[PAGE 4]]" in prompt
            else:
                # Le contexte ne contient plus que les titres.
                assert "aucun texte à extraire" in prompt
                assert "niveau 1 : Section 1" in prompt
                assert "[[PAGE 5]]" in prompt
                # Le texte des pages précédentes n'est pas renvoyé.
                assert "Contenu page 1" not in prompt
                assert "Contenu page 4" not in prompt

            return StructureExtracted(
                sections=[
                    SectionExtracted(
                        titre=f"Section {numero}",
                        ordre=0,
                        page_debut=1 if numero == 1 else 5,
                        page_fin=1 if numero == 1 else 5,
                    )
                ]
            )

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    texte = "\n".join(
        f"[[PAGE {numero}]]\nContenu page {numero}"
        for numero in range(1, 6)
    )

    resultat = extractor.extract_structure(texte)

    assert len(appels) == 2
    assert len(resultat) == 2
    assert resultat[0].ordre == 0
    assert resultat[1].ordre == 1
    assert "PARTIE 1/2" in appels[0]
    assert "PARTIE 2/2" in appels[1]


def test_extract_structure_empty_text():

    with pytest.raises(
        extractor.DocumentExtractionError
    ):
        extractor.extract_structure("   ")


# =====================================================
# Tâche 6 : Tests de protection des données personnelles
# =====================================================

def test_remove_personal_data_email():

    texte = "Contact : ayoub@example.com"

    resultat = privacy.remove_personal_data(texte)

    assert "ayoub@example.com" not in resultat
    assert privacy.REMPLACEMENT in resultat
    assert "Contact :" in resultat


def test_remove_personal_data_phone():

    texte = "Téléphone : +212 612345678"

    resultat = privacy.remove_personal_data(texte)

    assert "+212 612345678" not in resultat
    assert privacy.REMPLACEMENT in resultat


def test_remove_personal_data_name_and_address():

    texte = (
        "Nom et prénom : Ahmed Test\n"
        "Adresse : 12 rue Exemple"
    )

    resultat = privacy.remove_personal_data(texte)

    assert "Ahmed Test" not in resultat
    assert "12 rue Exemple" not in resultat
    assert resultat.count(privacy.REMPLACEMENT) >= 2


def test_remove_personal_data_identification_number():

    texte = "CIN : AB123456"

    resultat = privacy.remove_personal_data(texte)

    assert "AB123456" not in resultat
    assert privacy.REMPLACEMENT in resultat


def test_remove_personal_data_preserves_professional_information():

    texte = (
        "Assureur : AXA\n"
        "Produit : Assurance habitation\n"
        "Garantie : Incendie"
    )

    resultat = privacy.remove_personal_data(texte)

    assert "AXA" in resultat
    assert "Assurance habitation" in resultat
    assert "Incendie" in resultat


def test_remove_personal_data_empty_text():

    assert privacy.remove_personal_data("") == ""
    assert privacy.remove_personal_data("   ") == "   "


def test_remove_personal_data_invalid_input():

    with pytest.raises(TypeError):
        privacy.remove_personal_data(None)


# =====================================================
# Tâche 4/5/6 : Tests de l'identité des CG
# =====================================================

def test_validate_cg_identity_valid():
    identite = CGIdentityExtracted(
        assureur="AXA",
        produit="Assurance automobile",
        reference="CG-2026",
        numero_version="2026",
    )

    texte = (
        "AXA Conditions Générales "
        "Assurance automobile CG-2026 version 2026"
    )

    assert validate_cg_identity(identite, texte) == []


def test_validate_cg_identity_missing_optional_fields():
    identite = CGIdentityExtracted(
        assureur="AXA",
        produit="Assurance automobile",
        reference=None,
        numero_version=None,
    )

    texte = "AXA Conditions Générales Assurance automobile"

    assert validate_cg_identity(identite, texte) == []


def test_validate_cg_identity_detects_fabricated_values():
    identite = CGIdentityExtracted(
        assureur="AXA",
        produit="Assurance automobile",
        reference="REFERENCE-INVENTEE",
        numero_version=None,
    )

    texte = "AXA Conditions Générales Assurance automobile"

    problemes = validate_cg_identity(identite, texte)

    assert len(problemes) > 0


def test_extract_cg_identity_valid(monkeypatch):
    identite_attendue = CGIdentityExtracted(
        assureur="AXA",
        produit="Assurance automobile",
        reference="CG-2026",
        numero_version="2026",
    )

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            assert "AXA" in prompt
            assert schema == CGIdentityExtracted
            return identite_attendue

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    resultat = extractor.extract_cg_identity(
        "AXA Conditions Générales Assurance automobile CG-2026 version 2026"
    )

    assert resultat == identite_attendue


def test_extract_cg_identity_empty_text():
    with pytest.raises(
        extractor.DocumentExtractionError,
        match="texte vide",
    ):
        extractor.extract_cg_identity("")


def test_extract_cg_identity_llm_failure(monkeypatch):
    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            return None

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    with pytest.raises(
        extractor.DocumentExtractionError,
        match="JSON valide",
    ):
        extractor.extract_cg_identity(
            "AXA Conditions Générales Assurance automobile"
        )


def test_remove_personal_data_free_text_name_and_address():
    texte = (
        "Le souscripteur Ahmed Test habite "
        "au 12 rue Exemple."
    )

    resultat = remove_personal_data(texte)

    assert "Ahmed Test" not in resultat
    assert "12 rue Exemple" not in resultat


def test_remove_personal_data_preserves_insurance_references():
    texte = (
        "Référence contrat : AUTO-2025-12345\n"
        "Assureur : AXA\n"
        "Produit : Assurance automobile"
    )

    resultat = remove_personal_data(texte)

    assert "AUTO-2025-12345" in resultat
    assert "AXA" in resultat
    assert "Assurance automobile" in resultat


# =====================================================
# Tâche 5 : Tests de fusion des sections (chunks)
# =====================================================

def test_fusionner_sections_consecutives_et_doublons():
    sections = [
        SectionExtracted(
            titre="3. Garanties",
            niveau=1,
            ordre=0,
            page_debut=11,
            page_fin=12,
            clauses=[
                ClauseExtracted(
                    texte="Clause A",
                    theme="garanties",
                    ordre=5,
                ),
            ],
        ),
        SectionExtracted(
            titre="3.  GARANTIES",
            niveau=1,
            ordre=0,
            page_debut=13,
            page_fin=14,
            clauses=[
                ClauseExtracted(
                    texte="Clause A",
                    theme="garanties",
                    ordre=0,
                ),
                ClauseExtracted(
                    texte="Clause B",
                    theme="exclusions",
                    ordre=0,
                ),
            ],
        ),
    ]

    resultat = extractor._fusionner(sections)

    assert len(resultat) == 1
    assert resultat[0].page_debut == 11
    assert resultat[0].page_fin == 14
    assert [c.texte for c in resultat[0].clauses] == [
        "Clause A",
        "Clause B",
    ]
    assert [c.ordre for c in resultat[0].clauses] == [0, 1]
def test_normaliser_themes_corrige_theme_inconnu_et_texte_manquant():
    from src.llm.client import _normaliser_themes

    donnees = {
        "sections": [
            {
                "titre": "S",
                "clauses": [
                    {"texte": "A", "theme": "sanctions", "ordre": 0},
                    {"theme": "garanties", "ordre": 1},
                    {"texte": "C", "theme": "Garanties", "ordre": 2},
                    {"texte": "D", "theme": "inconnu", "ordre": 3},
                ],
                "sous_sections": [],
            }
        ]
    }

    resultat = _normaliser_themes(donnees)
    clauses = resultat["sections"][0]["clauses"]

    assert [c["texte"] for c in clauses] == ["A", "C", "D"]
    assert clauses[0]["theme"] == "obligations"
    assert clauses[1]["theme"] == "garanties"
    assert clauses[2]["theme"] == "autre"
def test_extract_structure_repli_en_deux_moities(monkeypatch):

    appels = []

    class FakeLLMClient:
        def ask_json(self, prompt, schema):
            appels.append(prompt)

            # Le chunk de deux pages échoue ; chaque page seule réussit.
            if "[[PAGE 1]]" in prompt and "[[PAGE 2]]" in prompt:
                return None

            numero = 1 if "[[PAGE 1]]" in prompt else 2

            return StructureExtracted(
                sections=[
                    SectionExtracted(
                        titre=f"Section {numero}",
                        ordre=0,
                        page_debut=numero,
                        page_fin=numero,
                    )
                ]
            )

    monkeypatch.setattr(
        extractor,
        "LLMClient",
        FakeLLMClient,
    )

    resultat = extractor.extract_structure(
        "[[PAGE 1]]\nContenu page 1\n[[PAGE 2]]\nContenu page 2"
    )

    assert len(appels) == 3
    assert [s.titre for s in resultat] == ["Section 1", "Section 2"]

def test_validate_structure_ignorer_titres():
    from src.structuration.validator import validate_structure

    section = SectionExtracted(
        titre="Statuts de la société",
        ordre=0,
        page_debut=1,
        page_fin=1,
        clauses=[
            ClauseExtracted(
                texte="Clause inventee absente du document source.",
                theme=ClauseTheme.AUTRE,
                ordre=0,
            )
        ],
    )

    source = "[[PAGE 1]] Texte different du document."

    assert len(validate_structure([section], source)) > 0
    assert validate_structure(
        [section], source, ignorer_titres=("STATUTS",)
    ) == []


def test_analyser_structure_classe_les_clauses_suspectes():
    from src.structuration.validator import analyser_structure

    section = SectionExtracted(
        titre="Garanties",
        ordre=0,
        page_debut=1,
        page_fin=1,
        clauses=[
            ClauseExtracted(
                texte="La garantie couvre les dommages materiels.",
                theme=ClauseTheme.GARANTIES,
                ordre=0,
            ),
            ClauseExtracted(
                texte="Zebra quartz fjord nimbus opaque velours.",
                theme=ClauseTheme.AUTRE,
                ordre=1,
            ),
        ],
    )

    source = "[[PAGE 1]] Garanties. La garantie couvre les dommages materiels."

    resultats = analyser_structure([section], source)

    assert len(resultats) == 1
    assert resultats[0]["categorie"] == "differente"
    assert resultats[0]["chemin"] == "sections[0].clauses[1]"