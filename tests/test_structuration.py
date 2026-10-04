import pytest
from pydantic import ValidationError

from src.structuration.schemas import ExtractedContract
from src.structuration.validator import clause_in_source, validate_facts

SOURCE = "Article 8.2  L'assureur peut resilier le contrat   a tout moment, sans preavis."


def _contract(texte="L'assureur peut resilier le contrat a tout moment, sans preavis.", **meta):
    base = {"id_contrat": "CTR-1", "compagnie_assurance": "Alpha", "type_contrat": "auto"}
    return ExtractedContract(
        contrat={**base, **meta},
        clauses=[{"id_clause": "CTR-1-C01", "categorie": "resiliation", "texte_original": texte}],
    )


def test_contrat_valide():
    assert _contract(date_effet="2025-01-01", date_expiration="2025-12-31").clauses[0].categorie == "resiliation"


def test_dates_incoherentes_rejetees():
    with pytest.raises(ValidationError):
        _contract(date_effet="2025-12-31", date_expiration="2025-01-01")


def test_categorie_inconnue_rejetee():
    with pytest.raises(ValidationError):
        ExtractedContract(
            contrat={"id_contrat": "C", "compagnie_assurance": "A", "type_contrat": "auto"},
            clauses=[{"id_clause": "C1", "categorie": "inconnue", "texte_original": "x" * 20}],
        )


def test_clause_presente_malgre_espaces():
    assert clause_in_source("resilier le contrat a tout moment", SOURCE)


def test_clause_inventee_detectee():
    issues = validate_facts(_contract(texte="La prime est remboursee integralement en fin d'annee."), SOURCE)
    assert issues and "CTR-1-C01" in issues[0]


def test_clause_fidele_sans_probleme():
    assert validate_facts(_contract(), SOURCE) == []
