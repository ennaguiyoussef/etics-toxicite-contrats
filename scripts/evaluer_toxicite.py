"""Script d'evaluation de la toxicite ETICS — Tache 6.

Responsable : Imane

Modes :
- validate : validation du Gold Standard.
- run      : evaluation V1 ou V2 avec reprise.
- compare  : comparaison des predictions sauvegardees.

Aucune ecriture dans Oracle.
"""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from config.settings import settings
from src.toxicity import classifier
from src.toxicity import evaluator
from src.toxicity.criteria import CRITERION_CODES
from src.llm.client import LLMClient


DEFAULT_OUTPUT = (
    ROOT / "data" / "staging" / "evaluation_toxicite"
)

PROMPTS_DIR = ROOT / "src" / "toxicity" / "prompts"


# ==================================================
# 1. Fonctions utilitaires
# ==================================================

def sha256_text(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def gold_hash(rows):

    content = json.dumps(
        rows,
        ensure_ascii=False,
        sort_keys=True,
    )

    return sha256_text(content)


def load_json(path):

    with Path(path).open(
        "r", encoding="utf-8"
    ) as file:

        return json.load(file)


def atomic_save(data, path):
    """Sauvegarde sans ecraser un JSON valide
    avant la fin de l'ecriture.
    """

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        )

    temporary.replace(path)

    return path


# ==================================================
# 2. Chargement des prompts
# ==================================================

def load_prompt(version):

    if version not in ("v1", "v2"):
        raise evaluator.EvaluationError(
            f"Version inconnue : {version}"
        )

    path = PROMPTS_DIR / (
        f"toxicity_{version}.txt"
    )

    if not path.is_file():
        raise evaluator.EvaluationError(
            f"Prompt introuvable : {path}"
        )

    text = path.read_text(
        encoding="utf-8-sig"
    ).strip()

    if not text:
        raise evaluator.EvaluationError(
            f"Prompt vide : {path}"
        )

    return text


# ==================================================
# 3. Metadonnees de l'experimentation
# ==================================================

def build_metadata(rows, version, prompt, model):

    return {
        "version_prompt": version,
        "modele": model,
        "hash_prompt": sha256_text(prompt),
        "hash_gold_standard": gold_hash(rows),
        "nombre_clauses": len(rows),
    }


# ==================================================
# 4. Reprise d'une evaluation
# ==================================================

def load_or_create_checkpoint(path, metadata):

    path = Path(path)

    if not path.exists():

        return {
            "metadata": metadata,
            "predictions": [],
        }

    checkpoint = load_json(path)

    if checkpoint.get("metadata") != metadata:

        raise evaluator.EvaluationError(
            "Checkpoint incompatible : "
            "modele, prompt ou Gold Standard modifie. "
            "Utiliser un autre dossier de sortie."
        )

    if not isinstance(
        checkpoint.get("predictions"), list
    ):
        raise evaluator.EvaluationError(
            "Checkpoint invalide."
        )

    return checkpoint


def validate_checkpoint(checkpoint, rows):

    expected_ids = {
        row["id"] for row in rows
    }

    seen = set()

    for row in checkpoint["predictions"]:

        clause_id = row.get("id")

        if clause_id not in expected_ids:
            raise evaluator.EvaluationError(
                f"Prediction inconnue : {clause_id}"
            )

        if clause_id in seen:
            raise evaluator.EvaluationError(
                f"Prediction dupliquee : {clause_id}"
            )

        labels = row.get("predictions")

        if (
            not isinstance(labels, dict)
            or set(labels) != set(CRITERION_CODES)
        ):
            raise evaluator.EvaluationError(
                f"Prediction incomplete : {clause_id}"
            )

        for label in labels.values():
            evaluator.normalize_label(label)

        seen.add(clause_id)

    return seen


# ==================================================
# 5. Classification experimentale
# ==================================================

def classify_experiment(row, llm, prompt):

    clause = {
        "reference": row["reference_clause"],
        "texte": row["texte"],
    }

    # Reutilisation du moteur T4.
    # Le prompt experimental est fourni directement.
    # Aucun changement du prompt de production.

    verdict = classifier._classer(
        clause,
        llm,
        prompt,
    )

    evaluations = verdict.evaluations()

    return {
        "id": row["id"],
        "predictions": {
            code: evaluations[code][0]
            for code in CRITERION_CODES
        },
        "justifications": {
            code: evaluations[code][1]
            for code in CRITERION_CODES
        },
    }


# ==================================================
# 6. Affichage des metriques
# ==================================================

def print_metrics(results):

    print("\n=== RESULTATS PAR CRITERE ===")

    print(
        f"{'Critere':<10}"
        f"{'Precision':>12}"
        f"{'Rappel':>12}"
        f"{'F1':>12}"
        f"{'Support':>10}"
    )

    for code in CRITERION_CODES:

        metric = results["par_critere"][code]

        print(
            f"{code:<10}"
            f"{metric['precision']:>11.2%} "
            f"{metric['recall']:>11.2%} "
            f"{metric['f1']:>11.2%} "
            f"{metric['support']:>10}"
        )

    print("\n=== RESULTATS GLOBAUX ===")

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

        value = results["global"][metric]

        print(f"{metric:<20}: {value:.2%}")


# ==================================================
# 7. Validation du Gold Standard
# ==================================================

def validate_gold(path):

    rows = evaluator.load_gold_standard(path)

    print("\n=== GOLD STANDARD ===")
    print("Nombre de clauses :", len(rows))

    for code in CRITERION_CODES:

        positive = sum(
            row["annotations"][code] == "OUI"
            for row in rows
        )

        negative = len(rows) - positive

        print(
            f"{code} : "
            f"{positive} OUI | "
            f"{negative} NON"
        )

        if positive == 0:

            print(
                f"  ATTENTION : aucun positif "
                f"pour {code}."
            )

    print("\n[OK] Gold Standard valide.")

    return rows


# ==================================================
# 8. Execution d'une evaluation
# ==================================================

def run_evaluation(
    gold_path,
    output_dir,
    version,
    max_clauses,
):

    rows = evaluator.load_gold_standard(
        gold_path
    )

    prompt = load_prompt(version)

    model = settings.llm_model

    if (
        not isinstance(model, str)
        or not model.strip()
    ):
        raise evaluator.EvaluationError(
            "LLM_MODEL non configure."
        )

    metadata = build_metadata(
        rows,
        version,
        prompt,
        model,
    )

    output_dir = Path(output_dir)

    checkpoint_path = (
        output_dir /
        f"predictions_{version}.json"
    )

    checkpoint = load_or_create_checkpoint(
        checkpoint_path,
        metadata,
    )

    completed = validate_checkpoint(
        checkpoint,
        rows,
    )

    pending = [
        row for row in rows
        if row["id"] not in completed
    ]

    batch = pending[:max_clauses]

    print("\n=== EVALUATION TOXICITE ===")
    print("Version :", version)
    print("Modele :", model)
    print("Clauses totales :", len(rows))
    print("Deja traitees :", len(completed))
    print("Restantes :", len(pending))
    print("Lot actuel :", len(batch))

    # Aucun client LLM si tout est deja disponible.

    if batch:

        if not settings.llm_api_key:

            raise evaluator.EvaluationError(
                "Cle API non configuree."
            )

        llm = LLMClient()

        if llm.model != model:

            raise evaluator.EvaluationError(
                "Modele LLM incoherent."
            )

        for row in batch:

            print(
                f"Classification : {row['id']}",
                flush=True,
            )

            prediction = classify_experiment(
                row,
                llm,
                prompt,
            )

            checkpoint["predictions"].append(
                prediction
            )

            atomic_save(
                checkpoint,
                checkpoint_path,
            )

            print(
                "[OK] Prediction sauvegardee.",
                flush=True,
            )

    predictions = checkpoint["predictions"]

    print(
        f"\nProgression : "
        f"{len(predictions)}/{len(rows)}"
    )

    if len(predictions) != len(rows):

        print(
            "Evaluation incomplete. "
            "Relancer la meme commande "
            "pour poursuivre."
        )

        return None

    results = evaluator.evaluate(
        rows,
        predictions,
    )

    results["metadata"] = metadata

    result_path = (
        output_dir /
        f"resultats_{version}.json"
    )

    atomic_save(results, result_path)

    print_metrics(results)

    print(
        "\n[OK] Evaluation complete :",
        result_path,
    )

    return results


# ==================================================
# 9. Comparaison V1 / V2
# ==================================================

def compare_saved(gold_path, output_dir):

    rows = evaluator.load_gold_standard(
        gold_path
    )

    output_dir = Path(output_dir)

    checkpoints = {}

    for version in ("v1", "v2"):

        path = (
            output_dir /
            f"predictions_{version}.json"
        )

        if not path.is_file():

            raise evaluator.EvaluationError(
                f"Predictions absentes : {path}"
            )

        data = load_json(path)

        metadata = data["metadata"]

        if (
            metadata["hash_gold_standard"]
            != gold_hash(rows)
        ):
            raise evaluator.EvaluationError(
                "Gold Standard incompatible."
            )

        if metadata["version_prompt"] != version:

            raise evaluator.EvaluationError(
                "Version de prompt incoherente."
            )

        validate_checkpoint(data, rows)

        checkpoints[version] = data

    v1 = checkpoints["v1"]
    v2 = checkpoints["v2"]

    if (
        v1["metadata"]["modele"]
        != v2["metadata"]["modele"]
    ):

        raise evaluator.EvaluationError(
            "Les deux evaluations doivent "
            "utiliser le meme modele."
        )

    results = evaluator.compare_versions(
        rows,
        v1["predictions"],
        v2["predictions"],
    )

    results["metadata_v1"] = v1["metadata"]
    results["metadata_v2"] = v2["metadata"]

    atomic_save(
        results,
        output_dir / "comparaison_v1_v2.json",
    )

    csv_path = (
        output_dir / "comparaison_v1_v2.csv"
    )

    with csv_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "critere",
            "precision_v1",
            "rappel_v1",
            "f1_v1",
            "precision_v2",
            "rappel_v2",
            "f1_v2",
            "delta_f1",
        ])

        print("\n=== COMPARAISON V1 / V2 ===")

        for code in CRITERION_CODES:

            row = results["par_critere"][code]

            old = row["v1"]
            new = row["v2"]

            writer.writerow([
                code,
                old["precision"],
                old["recall"],
                old["f1"],
                new["precision"],
                new["recall"],
                new["f1"],
                row["delta_f1"],
            ])

            print(
                f"{code} : "
                f"{old['f1']:.2%} -> "
                f"{new['f1']:.2%}"
            )

    print("\n=== COMPARAISON GLOBALE ===")

    for metric in ("micro_f1", "macro_f1"):

        values = results["global"][metric]

        print(
            f"{metric} : "
            f"{values['v1']:.2%} -> "
            f"{values['v2']:.2%}"
        )

    print("\n[OK] Comparaison exportee.")

    return results


# ==================================================
# 10. Interface PowerShell
# ==================================================

def positive_integer(value):

    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Entier positif attendu."
        ) from exc

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "Entier positif attendu."
        )

    return number


def main(argv=None):

    parser = argparse.ArgumentParser(
        description="Evaluation toxicite ETICS"
    )

    parser.add_argument(
        "mode",
        choices=[
            "validate",
            "run",
            "compare",
        ],
    )

    parser.add_argument(
        "--gold",
        type=Path,
        default=evaluator.GOLD_STANDARD_PATH,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )

    parser.add_argument(
        "--version",
        choices=["v1", "v2"],
        default="v1",
    )

    parser.add_argument(
        "--max-clauses",
        type=positive_integer,
        default=5,
    )

    parser.add_argument(
        "--allow-llm",
        action="store_true",
        help="Autorise les appels reels au LLM.",
    )

    args = parser.parse_args(argv)

    try:

        if args.mode == "validate":

            validate_gold(args.gold)

        elif args.mode == "run":

            if not args.allow_llm:

                parser.error(
                    "Le mode run exige --allow-llm."
                )

            run_evaluation(
                args.gold,
                args.output,
                args.version,
                args.max_clauses,
            )

        elif args.mode == "compare":

            compare_saved(
                args.gold,
                args.output,
            )

    except (
        evaluator.EvaluationError,
        classifier.ToxicityAnalysisError,
        OSError,
        ValueError,
    ) as exc:

        print(f"[ERREUR] {exc}")

        return 1

    return 0


if __name__ == "__main__":

    sys.exit(main())
