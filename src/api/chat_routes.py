"""Route /chat à intégrer dans l'application FastAPI d'Amina."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from src.rag.chatbot import ChatResponse, answer_question

router = APIRouter()


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    id_rapport: int = Field(gt=0)
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=5, ge=1, le=20)

    @field_validator('question')
    @classmethod
    def strip_question(cls, value):
        if not value.strip():
            raise ValueError('Question vide')
        return value.strip()


def resolve_version(id_rapport: int) -> int | None:
    """Résout la version CG du rapport en base, jamais via le frontend."""
    from src.database.connection import get_connection
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('''SELECT r.id_version_cg FROM RAPPORT r
                JOIN DOCUMENT_VERSION v ON v.id_version = r.id_version_cg
                JOIN DOCUMENT d ON d.id_document = v.id_document
                WHERE r.id_rapport = :r AND d.type_document = 'CG' ''', r=id_rapport)
            row = cur.fetchone()
    return int(row[0]) if row else None


@router.post('/chat', response_model=ChatResponse)
def chat(request: ChatRequest):
    # Amina : appliquer ici/au router le contrôle d'accès au rapport si multi-utilisateur.
    version = resolve_version(request.id_rapport)
    if version is None:
        raise HTTPException(status_code=404, detail='Rapport ou CG introuvable')
    return answer_question(request.question, version, request.k)
