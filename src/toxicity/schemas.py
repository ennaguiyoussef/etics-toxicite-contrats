"""Verdict produit par le LLM pour une clause (contrat d'interface de l'Etape 3)."""
from typing import Optional

from pydantic import BaseModel, model_validator

from src.toxicity.criteria import Criterion


class ToxicityVerdict(BaseModel):
    toxique: bool
    categorie_toxicite: Optional[Criterion] = None
    raison: str

    @model_validator(mode="after")
    def _categorie_si_toxique(self):
        if self.toxique and self.categorie_toxicite is None:
            raise ValueError("categorie_toxicite obligatoire quand toxique = true")
        return self
