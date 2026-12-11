"""Schémas de validation des analyses éthiques ETICS.

Responsable : Imane — Tâche 3
LLM : oui/non ; Oracle : OUI/NON ; score : nombre de oui.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from src.toxicity.criteria import CRITERION_CODES


class CriterionVerdict(BaseModel):
    """Résultat de l'analyse d'un seul critère."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    resultat: Literal["oui", "non"]
    justification: str

    @model_validator(mode="after")
    def validate_justification(self):
        if self.resultat == "oui" and not self.justification.strip():
            raise ValueError(
                "Une justification non vide est obligatoire "
                "pour un résultat positif."
            )
        return self

    @property
    def resultat_db(self) -> str:
        return self.resultat.upper()


class ToxicityVerdict(BaseModel):
    """Résultat complet de l'analyse éthique d'une clause."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    T01: CriterionVerdict
    T02: CriterionVerdict
    T03: CriterionVerdict
    T04: CriterionVerdict
    T05: CriterionVerdict
    T06: CriterionVerdict

    @property
    def score(self) -> int:
        """Calcule le nombre de critères positifs."""
        return sum(
            getattr(self, code).resultat == "oui"
            for code in CRITERION_CODES
        )

    def evaluations(self) -> dict[str, tuple[str, str | None]]:
        """Prépare les six évaluations au format du repository Oracle."""
        return {
            code: (
                getattr(self, code).resultat_db,
                getattr(self, code).justification.strip() or None,
            )
            for code in CRITERION_CODES
        }
