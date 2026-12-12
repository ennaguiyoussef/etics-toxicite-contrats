
"""Tests unitaires de l'evaluateur ETICS.

Responsable : Imane — Tache 6.

Aucun appel NVIDIA.
Aucune connexion Oracle.
"""

import csv
import json
from unittest.mock import Mock

import pytest

from src.toxicity.criteria import CRITERION_CODES
from src.toxicity import evaluator


# ==================================================
# Donnees fictives
# ==================================================

def make_labels(*positive_codes):

    return {
        code: (
            "OUI"
            if code in positive_codes
            else "NON"
        )
        for code in CRITERION_CODES
    }


def make_gold(clause_id="1", positive=("T01",)):

    return {
        "id": clause_id,
        "assureur": "Assureur fictif",
        "produit": "Produit fictif",
        "reference_clause": "Article 1",
        "texte": "Clause fictive pour les tests.",
        "commentaire": "",
        "annotations": make_labels(*positive),
    }


def make_prediction(
    clause_id="1",
    positive=("T01",),
):

    return {
        "id": clause_id,
        "predictions": make_labels(*positive),
    }


def write_csv(path, rows, columns=None):

    if columns is None:
        columns = evaluator.REQUIRED_COLUMNS

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
        )

        writer.writeheader()
        writer.writerows(rows)

    return path


def make_csv_row():

    return {
        "id": "1",
        "assureur": "Assureur fictif",
        "produit": "Produit fictif",
        "reference_clause": "Article 1",
        "texte": "Clause fictive.",
        **make_labels("T01", "T03"),
        "commentaire": "",
    }


# ==================================================
# 1. Validation des annotations
# ==================================================

@pytest.mark.parametrize(
    "value,expected",
    [
        ("oui", "OUI"),
        ("OUI", "OUI"),
        (" Oui ", "OUI"),
        ("non", "NON"),
        ("NON", "NON"),
        (" Non ", "NON"),
    ],
)
def test_normalize_label(value, expected):

    assert evaluator.normalize_label(
        value
    ) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        None,
        True,
        1,
        "MAYBE",
        "A CLARIFIER",
    ],
)
def test_invalid_label(value):

    with pytest.raises(
        evaluator.EvaluationError
    ):

        evaluator.normalize_label(value)


# ==================================================
# 2. Chargement du Gold Standard
# ==================================================

def test_load_gold_standard(tmp_path):

    path = write_csv(
        tmp_path / "gold.csv",
        [make_csv_row()],
    )

    rows = evaluator.load_gold_standard(path)

    assert len(rows) == 1
    assert rows[0]["id"] == "1"

    assert rows[0]["annotations"] == (
        make_labels("T01", "T03")
    )


def test_missing_csv(tmp_path):

    with pytest.raises(
        evaluator.EvaluationError,
        match="introuvable",
    ):

        evaluator.load_gold_standard(
            tmp_path / "missing.csv"
        )


def test_empty_gold_standard(tmp_path):

    path = write_csv(
        tmp_path / "gold.csv",
        [],
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="aucune clause",
    ):

        evaluator.load_gold_standard(path)


def test_missing_column(tmp_path):

    columns = [
        column
        for column in evaluator.REQUIRED_COLUMNS
        if column != "T06"
    ]

    path = write_csv(
        tmp_path / "gold.csv",
        [],
        columns=columns,
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="Colonnes manquantes",
    ):

        evaluator.load_gold_standard(path)


def test_duplicate_id(tmp_path):

    row = make_csv_row()

    path = write_csv(
        tmp_path / "gold.csv",
        [row, row],
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="duplique",
    ):

        evaluator.load_gold_standard(path)


def test_invalid_csv_annotation(tmp_path):

    row = make_csv_row()

    row["T03"] = "A CLARIFIER"

    path = write_csv(
        tmp_path / "gold.csv",
        [row],
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="Annotation invalide",
    ):

        evaluator.load_gold_standard(path)


def test_empty_csv_text(tmp_path):

    row = make_csv_row()

    row["texte"] = " "

    path = write_csv(
        tmp_path / "gold.csv",
        [row],
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="texte vide",
    ):

        evaluator.load_gold_standard(path)


def test_empty_csv_id(tmp_path):

    row = make_csv_row()

    row["id"] = ""

    path = write_csv(
        tmp_path / "gold.csv",
        [row],
    )

    with pytest.raises(
        evaluator.EvaluationError,
        match="identifiant absent",
    ):

        evaluator.load_gold_standard(path)


def test_multiline_csv_text(tmp_path):

    row = make_csv_row()

    row["texte"] = (
        "Premiere ligne, avec virgule.\n"
        "Deuxieme ligne."
    )

    path = write_csv(
        tmp_path / "gold.csv",
        [row],
    )

    rows = evaluator.load_gold_standard(path)

    assert rows[0]["texte"] == row["texte"]


def test_csv_utf8_bom(tmp_path):

    path = tmp_path / "gold.csv"

    write_csv(path, [make_csv_row()])

    content = path.read_text(
        encoding="utf-8"
    )

    path.write_text(
        content,
        encoding="utf-8-sig",
    )

    rows = evaluator.load_gold_standard(path)

    assert len(rows) == 1


# ==================================================
# 3. Calcul des metriques
# ==================================================

def test_compute_metrics():

    result = evaluator.compute_metrics({
        "TP": 3,
        "TN": 4,
        "FP": 1,
        "FN": 2,
    })

    assert result["precision"] == (
        pytest.approx(0.75)
    )

    assert result["recall"] == (
        pytest.approx(0.60)
    )

    assert result["f1"] == (
        pytest.approx(2 / 3)
    )

    assert result["accuracy"] == (
        pytest.approx(0.70)
    )

    assert result["support"] == 5


def test_zero_division():

    result = evaluator.compute_metrics({
        "TP": 0,
        "TN": 5,
        "FP": 0,
        "FN": 0,
    })

    assert result["precision"] == 0
    assert result["recall"] == 0
    assert result["f1"] == 0
    assert result["accuracy"] == 1


def test_no_decisions():

    result = evaluator.compute_metrics({
        "TP": 0,
        "TN": 0,
        "FP": 0,
        "FN": 0,
    })

    assert result["accuracy"] == 0
    assert result["f1"] == 0


# ==================================================
# 4. Evaluation globale
# ==================================================

def test_perfect_predictions():

    gold = [
        make_gold(
            positive=CRITERION_CODES
        )
    ]

    predictions = [
        make_prediction(
            positive=CRITERION_CODES
        )
    ]

    results = evaluator.evaluate(
        gold,
        predictions,
    )

    assert results["global"]["micro_f1"] == 1
    assert results["global"]["macro_f1"] == 1
    assert results["global"]["accuracy"] == 1
    assert results["global"]["accord_exact"] == 1
    assert results["erreurs"] == []


def test_confusion_matrix():

    gold = [
        make_gold("1", ("T01",)),
        make_gold("2", ("T01",)),
        make_gold("3", ()),
        make_gold("4", ()),
    ]

    predictions = [
        make_prediction("1", ("T01",)),
        make_prediction("2", ()),
        make_prediction("3", ("T01",)),
        make_prediction("4", ()),
    ]

    results = evaluator.evaluate(
        gold,
        predictions,
    )

    t01 = results["par_critere"]["T01"]

    assert t01["TP"] == 1
    assert t01["TN"] == 1
    assert t01["FP"] == 1
    assert t01["FN"] == 1

    assert t01["precision"] == 0.5
    assert t01["recall"] == 0.5
    assert t01["f1"] == 0.5


def test_micro_and_macro():

    gold = [
        make_gold("1", ("T01", "T03"))
    ]

    predictions = [
        make_prediction("1", ("T01", "T02"))
    ]

    result = evaluator.evaluate(
        gold,
        predictions,
    )

    assert result["nombre_decisions"] == 6

    assert result["global"]["micro_f1"] == (
        pytest.approx(0.5)
    )

    assert result["global"]["macro_f1"] == (
        pytest.approx(1 / 6)
    )

    assert result["global"]["accuracy"] == (
        pytest.approx(4 / 6)
    )

    assert result["global"]["accord_exact"] == 0


def test_all_negative_predictions():

    result = evaluator.evaluate(
        [make_gold(positive=())],
        [make_prediction(positive=())],
    )

    assert result["global"]["accuracy"] == 1
    assert result["global"]["accord_exact"] == 1

    # Aucun exemple positif pour les six criteres.
    assert result["global"]["micro_f1"] == 0


def test_error_identification():

    result = evaluator.evaluate(
        [make_gold("1", ("T01",))],
        [make_prediction("1", ("T02",))],
    )

    errors = result["erreurs"]

    assert len(errors) == 2

    assert errors[0]["critere"] == "T01"
    assert errors[0]["type_erreur"] == "FN"

    assert errors[1]["critere"] == "T02"
    assert errors[1]["type_erreur"] == "FP"


def test_different_row_order():

    gold = [
        make_gold("1"),
        make_gold("2"),
    ]

    predictions = [
        make_prediction("2"),
        make_prediction("1"),
    ]

    result = evaluator.evaluate(
        gold,
        predictions,
    )

    assert result["global"]["accuracy"] == 1


def test_missing_prediction():

    with pytest.raises(
        evaluator.EvaluationError,
        match="manquantes",
    ):

        evaluator.evaluate(
            [make_gold()],
            [],
        )


def test_extra_prediction():

    with pytest.raises(
        evaluator.EvaluationError,
        match="supplementaires",
    ):

        evaluator.evaluate(
            [make_gold("1")],
            [
                make_prediction("1"),
                make_prediction("2"),
            ],
        )


def test_duplicate_prediction():

    with pytest.raises(
        evaluator.EvaluationError,
        match="duplique",
    ):

        evaluator.evaluate(
            [make_gold("1")],
            [
                make_prediction("1"),
                make_prediction("1"),
            ],
        )


def test_empty_evaluation():

    with pytest.raises(
        evaluator.EvaluationError,
        match="vide",
    ):

        evaluator.evaluate([], [])


def test_missing_criterion():

    prediction = make_prediction()

    del prediction["predictions"]["T06"]

    with pytest.raises(
        evaluator.EvaluationError
    ):

        evaluator.evaluate(
            [make_gold()],
            [prediction],
        )


# ==================================================
# 5. Predictions avec LLM simule
# ==================================================

def test_predict_gold_standard():

    verdict = Mock()

    verdict.evaluations.return_value = {
        code: (
            "OUI" if code == "T01" else "NON",
            "Justification fictive.",
        )
        for code in CRITERION_CODES
    }

    classifier_mock = Mock(
        return_value=verdict
    )

    predictions = (
        evaluator.predict_gold_standard(
            [make_gold("1")],
            classify_fn=classifier_mock,
        )
    )

    assert len(predictions) == 1

    assert predictions[0]["predictions"] == (
        make_labels("T01")
    )

    assert predictions[0]["id"] == "1"

    classifier_mock.assert_called_once_with({
        "reference": "Article 1",
        "texte": "Clause fictive pour les tests.",
    })


def test_empty_prediction_input():

    classifier_mock = Mock()

    with pytest.raises(
        evaluator.EvaluationError
    ):

        evaluator.predict_gold_standard(
            [],
            classify_fn=classifier_mock,
        )

    classifier_mock.assert_not_called()


def test_classifier_error_propagated():

    classifier_mock = Mock(
        side_effect=RuntimeError(
            "LLM indisponible"
        )
    )

    with pytest.raises(
        RuntimeError,
        match="LLM indisponible",
    ):

        evaluator.predict_gold_standard(
            [make_gold()],
            classify_fn=classifier_mock,
        )


# ==================================================
# 6. Comparaison V1 / V2
# ==================================================

def test_compare_versions():

    gold = [
        make_gold("1", ("T01",))
    ]

    v1 = [
        make_prediction("1", ())
    ]

    v2 = [
        make_prediction("1", ("T01",))
    ]

    result = evaluator.compare_versions(
        gold,
        v1,
        v2,
    )

    t01 = result["par_critere"]["T01"]

    assert t01["v1"]["f1"] == 0
    assert t01["v2"]["f1"] == 1
    assert t01["delta_f1"] == 1

    assert result["global"]["micro_f1"][
        "delta"
    ] == 1


def test_comparison_same_clauses_required():

    with pytest.raises(
        evaluator.EvaluationError
    ):

        evaluator.compare_versions(
            [make_gold("1")],
            [make_prediction("1")],
            [make_prediction("2")],
        )


# ==================================================
# 7. Export des resultats
# ==================================================

def test_save_results(tmp_path):

    results = evaluator.evaluate(
        [make_gold()],
        [make_prediction()],
    )

    path = evaluator.save_results(
        results,
        tmp_path / "reports" / "resultats.json",
    )

    assert path.exists()

    saved = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved == results
