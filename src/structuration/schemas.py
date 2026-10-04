"""Schemas Pydantic : contrat d'interface entre le LLM (Etape 2) et le module database."""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

Categorie = Literal[
    "garanties", "exclusions", "resiliation", "franchise",
    "obligations", "indemnisation", "delai_de_carence",
]


class ContractMeta(BaseModel):
    id_contrat: str
    compagnie_assurance: str = Field(min_length=1)
    type_contrat: str = Field(min_length=1)
    numero_police: Optional[str] = None
    date_effet: Optional[date] = None
    date_expiration: Optional[date] = None
    duree_contrat: Optional[int] = Field(default=None, ge=0, description="en mois")
    montant_prime: Optional[float] = Field(default=None, ge=0)
    nom_assure: Optional[str] = None  # anonymise avant insertion (RGPD)

    @model_validator(mode="after")
    def _dates_coherentes(self):
        if self.date_effet and self.date_expiration and self.date_expiration < self.date_effet:
            raise ValueError("date_expiration anterieure a date_effet")
        return self


class ClauseExtracted(BaseModel):
    id_clause: str
    article_reference: Optional[str] = None
    categorie: Categorie
    texte_original: str = Field(min_length=10)


class ExtractedContract(BaseModel):
    contrat: ContractMeta
    clauses: list[ClauseExtracted] = Field(min_length=1)

    @model_validator(mode="after")
    def _ids_uniques(self):
        ids = [c.id_clause for c in self.clauses]
        if len(ids) != len(set(ids)):
            raise ValueError("id_clause en double")
        return self
