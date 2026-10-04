import pytest
from pydantic import ValidationError

from src.toxicity.evaluator import compute_metrics
from src.toxicity.schemas import ToxicityVerdict


def test_metriques():
    m = compute_metrics([1, 1, 0, 0, 1], [1, 0, 0, 1, 1])
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["accuracy"] == pytest.approx(3 / 5)


def test_metriques_sans_positif():
    assert compute_metrics([0, 0], [0, 0])["f1"] == 0.0


def test_verdict_toxique_exige_une_categorie():
    with pytest.raises(ValidationError):
        ToxicityVerdict(toxique=True, raison="abusif")
    assert ToxicityVerdict(toxique=False, raison="ok").categorie_toxicite is None
