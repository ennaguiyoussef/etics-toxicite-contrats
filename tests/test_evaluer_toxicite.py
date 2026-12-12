"""Tests du script d'evaluation ETICS — Tache 6.

Responsable : Imane.

Aucun appel NVIDIA.
Aucune connexion Oracle.
Aucune modification du Gold Standard reel.
"""

import csv
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import evaluer_toxicite as script
from src.toxicity import evaluator
from src.toxicity.criteria import CRITERION_CODES


# ==================================================
# 1. Environnement de test
# ==================================================

@pytest.fixture
def env(tmp_path, monkeypatch):

    gold_path = tmp_path / "gold.csv"
    output_dir = tmp_path / "results"

    rows = []

    for i in range(1, 4):

        row = {
            "id": f"C{i:03d}",
            "assureur": "Assureur fictif",
            "produit": "Produit fictif",
            "reference_clause": f"Article {i}",
            "texte": f"Clause fictive numero {i}.",
            "commentaire": "",
        }

        for code in CRITERION_CODES:

            row[code] = (
                "OUI" if code == "T01" else "NON"
            )

        rows.append(row)

    with gold_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=evaluator.REQUIRED_COLUMNS,
        )

        writer.writeheader()
        writer.writerows(rows)

    configuration = SimpleNamespace(
        llm_model="etics-test-model",
        llm_api_key="cle-fictive",
    )

    verdict = Mock()

    verdict.evaluations.return_value = {
        code: (
            "OUI" if code == "T01" else "NON",
            "Justification fictive.",
        )
        for code in CRITERION_CODES
    }

    llm = SimpleNamespace(
        model=configuration.llm_model
    )

    factory = Mock(return_value=llm)

    classify = Mock(return_value=verdict)

    prompts = {
        "v1": "Prompt fictif V1",
        "v2": "Prompt fictif V2",
    }

    monkeypatch.setattr(
        script,
        "settings",
        configuration,
    )

    monkeypatch.setattr(
        script,
        "LLMClient",
        factory,
    )

    monkeypatch.setattr(
        script,
        "load_prompt",
        lambda version: prompts[version],
    )

    monkeypatch.setattr(
        script.classifier,
        "_classer",
        classify,
    )

    return SimpleNamespace(
        gold=gold_path,
        output=output_dir,
        configuration=configuration,
        factory=factory,
        classify=classify,
        verdict=verdict,
        prompts=prompts,
    )


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def run(env, version="v1", limit=5):

    return script.run_evaluation(
        env.gold,
        env.output,
        version,
        limit,
    )


# ==================================================
# 2. Validation du Gold Standard
# ==================================================

def test_validate_without_llm(env):

    rows = script.validate_gold(env.gold)

    assert len(rows) == 3

    env.factory.assert_not_called()
    env.classify.assert_not_called()


def test_empty_gold_standard(env):

    with env.gold.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=evaluator.REQUIRED_COLUMNS,
        )

        writer.writeheader()

    with pytest.raises(
        evaluator.EvaluationError,
        match="aucune clause",
    ):

        run(env)

    env.factory.assert_not_called()


# ==================================================
# 3. Protection contre les appels accidentels
# ==================================================

def test_llm_requires_explicit_permission(env):

    with pytest.raises(SystemExit) as exc:

        script.main([
            "run",
            "--gold",
            str(env.gold),
        ])

    assert exc.value.code == 2

    env.factory.assert_not_called()


@pytest.mark.parametrize(
    "value",
    ["0", "-1", "abc"],
)
def test_invalid_batch_size(value):

    import argparse

    with pytest.raises(
        argparse.ArgumentTypeError
    ):

        script.positive_integer(value)


# ==================================================
# 4. Sauvegarde progressive
# ==================================================

def test_partial_evaluation(env):

    result = run(env, limit=1)

    assert result is None

    path = env.output / "predictions_v1.json"

    assert path.exists()

    checkpoint = read_json(path)

    assert len(
        checkpoint["predictions"]
    ) == 1

    assert checkpoint["predictions"][0][
        "id"
    ] == "C001"

    assert checkpoint["metadata"][
        "nombre_clauses"
    ] == 3

    assert env.classify.call_count == 1

    assert not (
        env.output / "resultats_v1.json"
    ).exists()


def test_metadata_saved(env):

    run(env, limit=1)

    checkpoint = read_json(
        env.output / "predictions_v1.json"
    )

    metadata = checkpoint["metadata"]

    assert metadata["version_prompt"] == "v1"

    assert metadata["modele"] == (
        "etics-test-model"
    )

    assert len(metadata["hash_prompt"]) == 64

    assert len(
        metadata["hash_gold_standard"]
    ) == 64


# ==================================================
# 5. Reprise automatique
# ==================================================

def test_resume_without_duplicates(env):

    run(env, limit=1)

    assert env.classify.call_count == 1

    result = run(env, limit=2)

    assert env.classify.call_count == 3

    assert result is not None

    checkpoint = read_json(
        env.output / "predictions_v1.json"
    )

    ids = [
        row["id"]
        for row in checkpoint["predictions"]
    ]

    assert ids == [
        "C001", "C002", "C003"
    ]

    assert len(ids) == len(set(ids))

    assert (
        env.output / "resultats_v1.json"
    ).exists()

    assert result["global"]["accuracy"] == 1


def test_completed_evaluation_no_llm(env):

    run(env, limit=3)

    env.factory.reset_mock()
    env.classify.reset_mock()

    result = run(env, limit=3)

    assert result is not None

    env.factory.assert_not_called()
    env.classify.assert_not_called()


# ==================================================
# 6. Reprise apres interruption
# ==================================================

def test_resume_after_failure(env):

    env.classify.side_effect = [
        env.verdict,
        RuntimeError("Interruption simulee"),
    ]

    with pytest.raises(
        RuntimeError,
        match="Interruption simulee",
    ):

        run(env, limit=3)

    checkpoint = read_json(
        env.output / "predictions_v1.json"
    )

    assert len(
        checkpoint["predictions"]
    ) == 1

    assert checkpoint["predictions"][0][
        "id"
    ] == "C001"

    env.classify.side_effect = None
    env.classify.reset_mock()

    result = run(env, limit=3)

    assert env.classify.call_count == 2

    assert result["nombre_clauses"] == 3


# ==================================================
# 7. Incompatibilite des checkpoints
# ==================================================

def test_model_change_rejected(env):

    run(env, limit=1)

    env.configuration.llm_model = (
        "nouveau-modele"
    )

    env.factory.reset_mock()

    with pytest.raises(
        evaluator.EvaluationError,
        match="Checkpoint incompatible",
    ):

        run(env)

    env.factory.assert_not_called()


def test_prompt_change_rejected(env):

    run(env, limit=1)

    env.prompts["v1"] = (
        "Prompt V1 modifie"
    )

    env.factory.reset_mock()

    with pytest.raises(
        evaluator.EvaluationError,
        match="Checkpoint incompatible",
    ):

        run(env)

    env.factory.assert_not_called()


def test_gold_change_rejected(env):

    run(env, limit=1)

    content = env.gold.read_text(
        encoding="utf-8"
    )

    content = content.replace(
        "Clause fictive numero 1.",
        "Clause modifiee.",
    )

    env.gold.write_text(
        content,
        encoding="utf-8",
    )

    env.factory.reset_mock()

    with pytest.raises(
        evaluator.EvaluationError,
        match="Checkpoint incompatible",
    ):

        run(env)

    env.factory.assert_not_called()


# ==================================================
# 8. Validation des predictions sauvegardees
# ==================================================

def test_duplicate_prediction_rejected(env):

    run(env, limit=1)

    path = env.output / "predictions_v1.json"

    checkpoint = read_json(path)

    checkpoint["predictions"].append(
        checkpoint["predictions"][0]
    )

    script.atomic_save(
        checkpoint,
        path,
    )

    env.factory.reset_mock()

    with pytest.raises(
        evaluator.EvaluationError,
        match="Prediction dupliquee",
    ):

        run(env)

    env.factory.assert_not_called()


def test_incomplete_prediction_rejected(env):

    run(env, limit=1)

    path = env.output / "predictions_v1.json"

    checkpoint = read_json(path)

    del checkpoint["predictions"][0][
        "predictions"
    ]["T06"]

    script.atomic_save(
        checkpoint,
        path,
    )

    env.factory.reset_mock()

    with pytest.raises(
        evaluator.EvaluationError,
        match="Prediction incomplete",
    ):

        run(env)

    env.factory.assert_not_called()


# ==================================================
# 9. Sauvegarde atomique
# ==================================================

def test_atomic_save(tmp_path):

    path = tmp_path / "checkpoint.json"

    script.atomic_save(
        {"version": 1},
        path,
    )

    script.atomic_save(
        {"version": 2},
        path,
    )

    assert read_json(path) == {
        "version": 2
    }

    assert not (
        tmp_path / "checkpoint.json.tmp"
    ).exists()


# ==================================================
# 10. Comparaison V1 / V2
# ==================================================

def test_compare_versions(env):

    # V1 : toutes les predictions NON.

    env.verdict.evaluations.return_value = {
        code: (
            "NON",
            "Justification fictive V1.",
        )
        for code in CRITERION_CODES
    }

    run(env, version="v1", limit=3)

    # V2 : T01 correctement detecte.

    env.verdict.evaluations.return_value = {
        code: (
            "OUI" if code == "T01" else "NON",
            "Justification fictive V2.",
        )
        for code in CRITERION_CODES
    }

    run(env, version="v2", limit=3)

    env.factory.reset_mock()
    env.classify.reset_mock()

    result = script.compare_saved(
        env.gold,
        env.output,
    )

    t01 = result["par_critere"]["T01"]

    assert t01["v1"]["f1"] == 0
    assert t01["v2"]["f1"] == 1
    assert t01["delta_f1"] == 1

    assert (
        env.output / "comparaison_v1_v2.json"
    ).exists()

    assert (
        env.output / "comparaison_v1_v2.csv"
    ).exists()

    env.factory.assert_not_called()
    env.classify.assert_not_called()


def test_compare_incomplete_evaluations(env):

    run(env, version="v1", limit=1)
    run(env, version="v2", limit=1)

    with pytest.raises(
        evaluator.EvaluationError,
        match="manquantes",
    ):

        script.compare_saved(
            env.gold,
            env.output,
        )


def test_compare_missing_version(env):

    run(env, version="v1", limit=3)

    with pytest.raises(
        evaluator.EvaluationError,
        match="Predictions absentes",
    ):

        script.compare_saved(
            env.gold,
            env.output,
        )


# ==================================================
# 11. Absence de fuite des annotations
# ==================================================

def test_annotations_not_sent_to_llm(env):

    run(env, limit=1)

    clause, llm, prompt = (
        env.classify.call_args.args
    )

    assert set(clause) == {
        "reference",
        "texte",
    }

    assert "annotations" not in clause
    assert "commentaire" not in clause

    for code in CRITERION_CODES:

        assert code not in clause

    assert prompt == env.prompts["v1"]


# ==================================================
# 12. Absence de modification du prompt de production
# ==================================================

def test_production_prompt_unchanged(env):

    original_version = (
        script.classifier.PROMPT_VERSION
    )

    original_path = (
        script.classifier.PROMPT_PATH
    )

    run(env, version="v2", limit=1)

    assert (
        script.classifier.PROMPT_VERSION
        == original_version
    )

    assert (
        script.classifier.PROMPT_PATH
        == original_path
    )
