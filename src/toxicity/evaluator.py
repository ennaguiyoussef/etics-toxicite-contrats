"""Evaluation des analyses ethiques ETICS.

Responsable : Imane — Tache 6.

Evaluation multi-label sur les six criteres du Gold Standard.
Aucune dependance externe pour le calcul des metriques.
"""

import csv
import json
from pathlib import Path

from src.toxicity.criteria import CRITERION_CODES


ROOT = Path(__file__).resolve().parents[2]

GOLD_STANDARD_PATH = (
    ROOT / "data" / "gold_standard" / "clauses_annotees.csv"
)

REQUIRED_COLUMNS = (
    "id",
    "assureur",
    "produit",
    "reference_clause",
    "texte",
    *CRITERION_CODES,
    "commentaire",
)


class EvaluationError(ValueError):
    """Donnees d'evaluation absentes ou invalides."""


# ==================================================
# 1. Validation des annotations
# ==================================================

def normalize_label(value):
    """Normalise une annotation binaire OUI/NON."""

    if not isinstance(value, str):
        raise EvaluationError("Annotation non textuelle.")

    value = value.strip().upper()

    if value not in ("OUI", "NON"):
        raise EvaluationError(
            f"Annotation invalide : {value!r}. "
            "OUI ou NON attendu."
        )

    return value


def _normalize_labels(labels):
    """Valide la presence exacte des six criteres."""

    if not isinstance(labels, dict):
        raise EvaluationError(
            "Les annotations doivent etre un dictionnaire."
        )

    if set(labels) != set(CRITERION_CODES):
        raise EvaluationError(
            "Les six criteres T01 a T06 sont requis."
        )

    return {
        code: normalize_label(labels[code])
        for code in CRITERION_CODES
    }


# ==================================================
# 2. Chargement du Gold Standard
# ==================================================

def load_gold_standard(path=GOLD_STANDARD_PATH):
    """Charge et valide les clauses annotees."""

    path = Path(path)

    if not path.is_file():
        raise EvaluationError(
            f"Gold Standard introuvable : {path}"
        )

    clauses = []
    seen_ids = set()

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        headers = reader.fieldnames or []

        if len(headers) != len(set(headers)):
            raise EvaluationError(
                "Colonnes CSV dupliquees."
            )

        missing = set(REQUIRED_COLUMNS) - set(headers)

        if missing:
            raise EvaluationError(
                f"Colonnes manquantes : {sorted(missing)}"
            )

        for row in reader:

            line = reader.line_num

            if None in row or any(
                value is None for value in row.values()
            ):
                raise EvaluationError(
                    f"Ligne {line} : structure CSV invalide."
                )

            clause_id = row["id"].strip()
            texte = row["texte"].strip()

            if not clause_id:
                raise EvaluationError(
                    f"Ligne {line} : identifiant absent."
                )

            if clause_id in seen_ids:
                raise EvaluationError(
                    f"Identifiant duplique : {clause_id}"
                )

            if not texte:
                raise EvaluationError(
                    f"Clause {clause_id} : texte vide."
                )

            try:
                annotations = _normalize_labels({
                    code: row[code]
                    for code in CRITERION_CODES
                })

            except EvaluationError as exc:
                raise EvaluationError(
                    f"Clause {clause_id} : {exc}"
                ) from exc

            seen_ids.add(clause_id)

            clauses.append({
                "id": clause_id,
                "assureur": row["assureur"].strip(),
                "produit": row["produit"].strip(),
                "reference_clause": (
                    row["reference_clause"].strip()
                ),
                "texte": texte,
                "commentaire": row["commentaire"].strip(),
                "annotations": annotations,
            })

    if not clauses:
        raise EvaluationError(
            "Le Gold Standard ne contient aucune "
            "clause annotee."
        )

    return clauses


# ==================================================
# 3. Calcul des metriques
# ==================================================

def safe_divide(numerator, denominator):
    """Retourne 0 lorsque le denominateur est nul."""

    if denominator == 0:
        return 0.0

    return numerator / denominator


def _empty_counts():
    return {
        "TP": 0,
        "TN": 0,
        "FP": 0,
        "FN": 0,
    }


def _decision(expected, predicted):

    if expected == "OUI":
        return "TP" if predicted == "OUI" else "FN"

    return "FP" if predicted == "OUI" else "TN"


def compute_metrics(counts):
    """Calcule les metriques d'une matrice de confusion."""

    tp = counts["TP"]
    tn = counts["TN"]
    fp = counts["FP"]
    fn = counts["FN"]

    total = tp + tn + fp + fn

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)

    f1 = safe_divide(
        2 * tp,
        2 * tp + fp + fn,
    )

    accuracy = safe_divide(tp + tn, total)

    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
        "support": tp + fn,
        "support_negatif": tn + fp,
    }


# ==================================================
# 4. Validation des ensembles a comparer
# ==================================================

def _index_rows(rows, label_key):

    indexed = {}

    for row in rows:

        clause_id = row.get("id")

        if (
            not isinstance(clause_id, str)
            or not clause_id.strip()
        ):
            raise EvaluationError(
                "Identifiant de clause invalide."
            )

        clause_id = clause_id.strip()

        if clause_id in indexed:
            raise EvaluationError(
                f"Identifiant duplique : {clause_id}"
            )

        indexed[clause_id] = _normalize_labels(
            row.get(label_key)
        )

    return indexed


# ==================================================
# 5. Evaluation globale
# ==================================================

def evaluate(gold_rows, prediction_rows):
    """Compare les annotations humaines aux predictions.

    Les deux ensembles doivent contenir exactement
    les memes identifiants de clauses.
    """

    gold = _index_rows(
        gold_rows,
        "annotations",
    )

    predictions = _index_rows(
        prediction_rows,
        "predictions",
    )

    if not gold:
        raise EvaluationError(
            "Ensemble d'evaluation vide."
        )

    if set(gold) != set(predictions):

        missing = sorted(
            set(gold) - set(predictions)
        )

        extra = sorted(
            set(predictions) - set(gold)
        )

        raise EvaluationError(
            f"Predictions manquantes : {missing} ; "
            f"predictions supplementaires : {extra}"
        )

    counts = {
        code: _empty_counts()
        for code in CRITERION_CODES
    }

    errors = []
    exact_matches = 0

    for clause_id, expected in gold.items():

        predicted = predictions[clause_id]

        if expected == predicted:
            exact_matches += 1

        for code in CRITERION_CODES:

            decision = _decision(
                expected[code],
                predicted[code],
            )

            counts[code][decision] += 1

            if decision in ("FP", "FN"):

                errors.append({
                    "id": clause_id,
                    "critere": code,
                    "annotation": expected[code],
                    "prediction": predicted[code],
                    "type_erreur": decision,
                })

    per_criterion = {
        code: compute_metrics(counts[code])
        for code in CRITERION_CODES
    }

    global_counts = {
        key: sum(
            counts[code][key]
            for code in CRITERION_CODES
        )
        for key in ("TP", "TN", "FP", "FN")
    }

    micro = compute_metrics(global_counts)

    macro = {
        metric: sum(
            per_criterion[code][metric]
            for code in CRITERION_CODES
        ) / len(CRITERION_CODES)
        for metric in (
            "precision",
            "recall",
            "f1",
            "accuracy",
        )
    }

    total_clauses = len(gold)

    return {
        "nombre_clauses": total_clauses,

        "nombre_decisions": (
            total_clauses * len(CRITERION_CODES)
        ),

        "par_critere": per_criterion,

        "global": {
            "micro_precision": micro["precision"],
            "micro_recall": micro["recall"],
            "micro_f1": micro["f1"],

            "macro_precision": macro["precision"],
            "macro_recall": macro["recall"],
            "macro_f1": macro["f1"],

            "accuracy": micro["accuracy"],

            "accord_exact": safe_divide(
                exact_matches,
                total_clauses,
            ),

            "TP": micro["TP"],
            "TN": micro["TN"],
            "FP": micro["FP"],
            "FN": micro["FN"],
        },

        "erreurs": errors,
    }


# ==================================================
# 6. Generation des predictions
# ==================================================

def predict_gold_standard(
    gold_rows,
    classify_fn=None,
):
    """Genere les predictions du classifier.

    Attention : sans classify_fn simulee,
    cette fonction appelle le vrai LLM.
    """

    gold_rows = list(gold_rows)

    gold = _index_rows(
        gold_rows,
        "annotations",
    )

    if not gold:
        raise EvaluationError(
            "Aucune clause a classifier."
        )

    for row in gold_rows:
        if (
            not isinstance(row.get("texte"), str)
            or not row["texte"].strip()
        ):
            raise EvaluationError(
                f"Clause {row['id']} : texte vide."
            )

    if classify_fn is None:
        from src.toxicity.classifier import (
            classify_clause,
        )

        classify_fn = classify_clause

    predictions = []

    for row in gold_rows:

        clause = {
            "reference": row.get("reference_clause"),
            "texte": row["texte"],
        }

        # Les clauses du Gold Standard doivent
        # avoir ete qualifiees CG en amont.

        verdict = classify_fn(clause)

        evaluations = verdict.evaluations()

        labels = {
            code: value[0]
            for code, value in evaluations.items()
        }

        predictions.append({
            "id": row["id"],
            "predictions": _normalize_labels(labels),
            "justifications": {
                code: value[1]
                for code, value in evaluations.items()
            },
        })

    return predictions


# ==================================================
# 7. Comparaison V1 et V2
# ==================================================

def compare_versions(
    gold_rows,
    predictions_v1,
    predictions_v2,
):
    """Compare deux versions sur les memes annotations."""

    gold_rows = list(gold_rows)

    v1 = evaluate(gold_rows, predictions_v1)
    v2 = evaluate(gold_rows, predictions_v2)

    comparison = {}

    for code in CRITERION_CODES:

        old = v1["par_critere"][code]
        new = v2["par_critere"][code]

        comparison[code] = {
            "v1": {
                metric: old[metric]
                for metric in (
                    "precision", "recall", "f1"
                )
            },
            "v2": {
                metric: new[metric]
                for metric in (
                    "precision", "recall", "f1"
                )
            },
            "delta_f1": new["f1"] - old["f1"],
        }

    global_comparison = {}

    for metric in (
        "micro_precision",
        "micro_recall",
        "micro_f1",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "accuracy",
        "accord_exact",
    ):

        old = v1["global"][metric]
        new = v2["global"][metric]

        global_comparison[metric] = {
            "v1": old,
            "v2": new,
            "delta": new - old,
        }

    return {
        "nombre_clauses": len(gold_rows),
        "par_critere": comparison,
        "global": global_comparison,
        "details_v1": v1,
        "details_v2": v2,
    }


# ==================================================
# 8. Export JSON
# ==================================================

def save_results(results, path):
    """Exporte les resultats d'evaluation en JSON."""

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        )

    return path
