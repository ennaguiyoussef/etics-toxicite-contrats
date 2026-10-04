"""Evaluation sur le Gold Standard (annotation manuelle de l'equipe)."""


def compute_metrics(y_true: list[int], y_pred: list[int]) -> dict:
    """Precision, rappel, F1 et exactitude pour la classe 'toxique' (1)."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true et y_pred doivent avoir la meme longueur")
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(y_true) if y_true else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "accuracy": accuracy}
