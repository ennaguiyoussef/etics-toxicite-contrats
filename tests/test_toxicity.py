"""Tests unitaires ETICS — Imane, Tâche 3. Sans API ni Oracle."""
import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.toxicity.criteria import (
    CRITERIA, CRITERIA_BY_CODE, CRITERION_CODES, CRITERE, get_criterion,
)
from src.toxicity.schemas import CriterionVerdict, ToxicityVerdict

ROOT = Path(__file__).resolve().parents[1]
PROMPT_PATH = ROOT / "src" / "toxicity" / "prompts" / "toxicity_v1.txt"
SEED_PATH = ROOT / "sql" / "seed" / "seed_criteres.sql"
EXPECTED_CODES = ("T01", "T02", "T03", "T04", "T05", "T06")


def make_verdict(positive_codes=()):
    return {
        code: {
            "resultat": "oui" if code in positive_codes else "non",
            "justification": "Justification fictive pour le test."
            if code in positive_codes else "",
        }
        for code in EXPECTED_CODES
    }


# 1. Référentiel

def test_number_of_criteria():
    assert len(CRITERIA) == 6


def test_criterion_codes():
    assert CRITERION_CODES == EXPECTED_CODES


def test_unique_criterion_codes():
    codes = [c["code"] for c in CRITERIA]
    assert len(codes) == len(set(codes))


@pytest.mark.parametrize("code", EXPECTED_CODES)
def test_required_criterion_fields(code):
    criterion = CRITERIA_BY_CODE[code]
    required_fields = {
        "code", "libelle", "question", "definition", "question_annotation",
        "oui", "non", "exemple", "remarque",
    }
    assert required_fields.issubset(criterion)
    for field in required_fields:
        assert isinstance(criterion[field], str)
        assert criterion[field].strip()


def test_get_criterion():
    criterion = get_criterion("T01")
    assert criterion["code"] == "T01"
    assert criterion["libelle"] == "Transparence"


def test_unknown_criterion():
    with pytest.raises(ValueError):
        get_criterion("T99")


def test_get_criterion_returns_copy():
    criterion = get_criterion("T01")
    criterion["libelle"] = "Modification fictive"
    assert CRITERIA_BY_CODE["T01"]["libelle"] == "Transparence"


# 2. Correspondance SQL

def test_sql_seed_exists():
    assert SEED_PATH.is_file()


def test_criteria_match_sql_seed():
    sql = SEED_PATH.read_text(encoding="utf-8")
    pattern = (
        r"INSERT\s+INTO\s+CRITERE\s*"
        r"\(\s*code\s*,\s*libelle\s*,\s*question\s*\)"
        r"\s*VALUES\s*\("
        r"\s*'((?:''|[^'])*)'\s*,"
        r"\s*'((?:''|[^'])*)'\s*,"
        r"\s*'((?:''|[^'])*)'\s*\)"
    )
    matches = re.findall(pattern, sql, flags=re.IGNORECASE)
    sql_criteria = [
        {"code": code.replace("''", "'"), "libelle": libelle.replace("''", "'"),
         "question": question.replace("''", "'")}
        for code, libelle, question in matches
    ]
    assert len(sql_criteria) == 6
    assert sql_criteria == list(CRITERE)


# 3. Validation d'un critère

def test_positive_verdict():
    verdict = CriterionVerdict(resultat="oui", justification="Le délai reste imprécis.")
    assert verdict.resultat == "oui"


def test_negative_verdict():
    verdict = CriterionVerdict(resultat="non", justification="")
    assert verdict.resultat == "non"


def test_negative_verdict_with_context_limitation():
    verdict = CriterionVerdict(resultat="non", justification="Contexte contractuel insuffisant.")
    assert verdict.justification != ""


@pytest.mark.parametrize("justification", ["", " ", "   ", "\n", "\t"])
def test_positive_requires_justification(justification):
    with pytest.raises(ValidationError):
        CriterionVerdict(resultat="oui", justification=justification)


@pytest.mark.parametrize("resultat", ["OUI", "NON", "yes", "no", "peut-être", "À CLARIFIER", "", True, False, 1, None])
def test_invalid_resultat(resultat):
    with pytest.raises(ValidationError):
        CriterionVerdict(resultat=resultat, justification="Test")


def test_missing_justification():
    with pytest.raises(ValidationError):
        CriterionVerdict(resultat="oui")


def test_null_justification():
    with pytest.raises(ValidationError):
        CriterionVerdict(resultat="non", justification=None)


def test_extra_criterion_field():
    with pytest.raises(ValidationError):
        CriterionVerdict(resultat="non", justification="", confidence=0.9)


# 4. Verdict complet

def test_complete_verdict():
    assert isinstance(ToxicityVerdict.model_validate(make_verdict()), ToxicityVerdict)


@pytest.mark.parametrize("code", EXPECTED_CODES)
def test_missing_criterion(code):
    data = make_verdict()
    del data[code]
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate(data)


def test_extra_criterion():
    data = make_verdict()
    data["T07"] = {"resultat": "non", "justification": ""}
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate(data)


def test_empty_verdict():
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate({})


def test_invalid_nested_verdict():
    data = make_verdict()
    data["T03"] = {"resultat": "oui", "justification": ""}
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate(data)


# 5. Score

@pytest.mark.parametrize("expected_score", range(7))
def test_score(expected_score):
    verdict = ToxicityVerdict.model_validate(make_verdict(EXPECTED_CODES[:expected_score]))
    assert verdict.score == expected_score


def test_multiple_positive_criteria():
    assert ToxicityVerdict.model_validate(make_verdict(("T01", "T03", "T06"))).score == 3


def test_score_not_in_json_output():
    assert "score" not in ToxicityVerdict.model_validate(make_verdict()).model_dump()


def test_llm_cannot_provide_score():
    data = make_verdict()
    data["score"] = 6
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate(data)


# 6. Persistance Oracle — dictionnaire de tuples

@pytest.mark.parametrize("resultat, expected", [("oui", "OUI"), ("non", "NON")])
def test_database_resultat(resultat, expected):
    assert CriterionVerdict(resultat=resultat, justification="Test").resultat_db == expected


def test_database_evaluations_count():
    assert len(ToxicityVerdict.model_validate(make_verdict()).evaluations()) == 6


def test_database_evaluations_content():
    verdict = ToxicityVerdict.model_validate(make_verdict(("T01", "T03")))
    evaluations = verdict.evaluations()
    assert isinstance(evaluations, dict)
    assert set(evaluations) == set(EXPECTED_CODES)
    for code, (resultat, justification) in evaluations.items():
        if code in ("T01", "T03"):
            assert resultat == "OUI"
            assert justification is not None
            assert justification.strip()
        else:
            assert resultat == "NON"
            assert justification is None


def test_database_score_consistency():
    verdict = ToxicityVerdict.model_validate(make_verdict(("T02", "T04", "T06")))
    database_score = sum(resultat == "OUI" for resultat, justification in verdict.evaluations().values())
    assert database_score == verdict.score


def test_database_preserves_context_limitation():
    data = make_verdict()
    data["T01"]["justification"] = "Contexte contractuel insuffisant."
    verdict = ToxicityVerdict.model_validate(data)
    assert verdict.evaluations()["T01"] == ("NON", "Contexte contractuel insuffisant.")


def test_database_blank_justification_becomes_none():
    data = make_verdict()
    data["T01"]["justification"] = "   "
    verdict = ToxicityVerdict.model_validate(data)
    assert verdict.evaluations()["T01"] == ("NON", None)


# 7. JSON

def test_json_deserialization():
    verdict = ToxicityVerdict.model_validate_json(json.dumps(make_verdict(("T01", "T05"))))
    assert verdict.score == 2


def test_invalid_json():
    with pytest.raises(ValidationError):
        ToxicityVerdict.model_validate_json("Ceci n'est pas du JSON.")


def test_json_schema_required_criteria():
    assert set(ToxicityVerdict.model_json_schema()["required"]) == set(EXPECTED_CODES)


def test_json_schema_forbids_extra_fields():
    assert ToxicityVerdict.model_json_schema()["additionalProperties"] is False


# 8. Prompt

@pytest.fixture
def prompt_text():
    return PROMPT_PATH.read_text(encoding="utf-8")


def test_prompt_exists():
    assert PROMPT_PATH.is_file()


def test_prompt_not_empty(prompt_text):
    assert prompt_text.strip()


@pytest.mark.parametrize("code", EXPECTED_CODES)
def test_prompt_contains_criterion(prompt_text, code):
    assert code in prompt_text


def test_prompt_cg_scope(prompt_text):
    assert "Conditions Générales" in prompt_text
    assert "Conditions Particulières" in prompt_text
    assert "annexes indépendantes" in prompt_text


def test_prompt_target_and_context(prompt_text):
    assert "clause cible" in prompt_text.lower()
    assert "contexte" in prompt_text.lower()


def test_prompt_json_format(prompt_text):
    assert "JSON" in prompt_text
    assert '"resultat"' in prompt_text
    assert '"justification"' in prompt_text


def test_prompt_positive_justification(prompt_text):
    assert "obligatoire" in prompt_text.lower()


def test_prompt_excludes_score(prompt_text):
    assert "Ne retourne ni score" in prompt_text


def test_prompt_example_matches_schema(prompt_text):
    marker = "Structure attendue :"
    assert marker in prompt_text
    example_text = prompt_text.split(marker, 1)[1].lstrip()
    example, _ = json.JSONDecoder().raw_decode(example_text)
    verdict = ToxicityVerdict.model_validate(example)
    assert isinstance(verdict, ToxicityVerdict)
    assert verdict.score == 0
