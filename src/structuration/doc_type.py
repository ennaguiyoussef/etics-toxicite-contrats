"""
Classe le document reçu : CP, CG, AVENANT, ANNEXE ou NOTICE.

Responsable : Ayoub · Tâche 3 (board Trello)

À écrire :
- Lire les 2 premières pages
- Renvoyer le type + un niveau de confiance ; erreur claire si le type ne correspond pas à l'étape

Fichier squelette : rien n'est encore implémenté ici.
"""



from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from src.llm.client import LLMClient


class DocumentType(str, Enum):
    CP = "CP"
    CG = "CG"
    AVENANT = "AVENANT"
    ANNEXE = "ANNEXE"
    NOTICE = "NOTICE"


class DocumentTypeResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type_document: DocumentType
    confiance: float = Field(ge=0.0, le=1.0)


class DocumentTypeError(ValueError):
    """Erreur de classification du document."""


# Seuil minimal de confiance défini pour la classification
SEUIL_CONFIANCE = 0.75


def detect_document_type(
    texte: str,
    type_attendu: str | None = None,
) -> dict:
    """
    Classe un document à partir du texte de ses deux premières pages.

    Args:
        texte: Texte extrait des deux premières pages.
        type_attendu: Type attendu à cette étape (optionnel).

    Returns:
        Dictionnaire contenant type_document et confiance.

    Raises:
        DocumentTypeError: Si le texte est vide, la confiance est faible,
        le LLM échoue ou le type obtenu est inattendu.
    """

    if not isinstance(texte, str) or not texte.strip():
        raise DocumentTypeError(
            "Impossible de classifier le document : texte vide."
        )

    if type_attendu is not None:
        try:
            type_attendu = DocumentType(type_attendu)
        except ValueError:
            raise DocumentTypeError(
                f"Type attendu invalide : {type_attendu}."
            )

    prompt_path = (
        Path(__file__).parent
        / "prompts"
        / "classification_document_v1.txt"
    )

    if not prompt_path.is_file():
        raise DocumentTypeError(
            f"Prompt de classification introuvable : {prompt_path}"
        )

    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = (
        f"{prompt_template}\n\n"
        "Voici le texte des deux premières pages du document :\n\n"
        f"{texte}"
    )

    llm = LLMClient()
    resultat = llm.ask_json(prompt, DocumentTypeResult)

    if resultat is None:
        raise DocumentTypeError(
            "Échec de la classification : le LLM n'a pas retourné "
            "une réponse JSON valide après deux tentatives."
        )

    if resultat.confiance < SEUIL_CONFIANCE:
        raise DocumentTypeError(
            f"Classification incertaine : type={resultat.type_document.value}, "
            f"confiance={resultat.confiance:.2f}. "
            f"Seuil minimal requis : {SEUIL_CONFIANCE:.2f}."
        )

    if (
        type_attendu is not None
        and resultat.type_document != type_attendu
    ):
        raise DocumentTypeError(
            f"Type de document inattendu : "
            f"{resultat.type_document.value}. "
            f"Type attendu : {type_attendu.value}."
        )

    return {
        "type_document": resultat.type_document.value,
        "confiance": resultat.confiance,
    }
