
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictSchema(BaseModel):
    """Base schema: reject unexpected fields."""

    model_config = ConfigDict(extra="forbid")


class ClauseTheme(str, Enum):
    GARANTIES = "garanties"
    EXCLUSIONS = "exclusions"
    RESILIATION = "resiliation"
    FRANCHISE = "franchise"
    OBLIGATIONS = "obligations"
    INDEMNISATION = "indemnisation"
    DELAI_DE_CARENCE = "delai_de_carence"
    AUTRE = "autre"


class CPExtracted(StrictSchema):
    assureur: str = Field(min_length=1)
    produit: str = Field(min_length=1)
    reference_cg: str | None = None
    version_cg: str | None = None
    garanties: list[str] = Field(default_factory=list)
    options: list[str] = Field(default_factory=list)


class CGIdentityExtracted(StrictSchema):
    assureur: str = Field(min_length=1)
    produit: str = Field(min_length=1)
    reference: str | None = None
    numero_version: str | None = None

class SectionExtracted(StrictSchema):
    titre: str | None = None
    niveau: int = Field(default=1, ge=1)
    ordre: int = Field(ge=0)
    page_debut: int | None = Field(default=None, ge=1)
    page_fin: int | None = Field(default=None, ge=1)

    clauses: list["ClauseExtracted"] = Field(
        default_factory=list
    )

    sous_sections: list["SectionExtracted"] = Field(
        default_factory=list
    )
    @model_validator(mode="after")
    def validate_pages(self):
        if (
            self.page_debut is not None
            and self.page_fin is not None
            and self.page_fin < self.page_debut
        ):
            raise ValueError("page_fin must be >= page_debut")
        return self


class ClauseExtracted(StrictSchema):
    reference: str | None = None
    texte: str = Field(min_length=1)
    theme: ClauseTheme
    ordre: int = Field(ge=0)

class StructureExtracted(StrictSchema):
    sections: list[SectionExtracted] = Field(
        default_factory=list
    )
