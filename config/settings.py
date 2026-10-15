"""
Lit le .env et expose les réglages (Oracle, LLM, dossiers).

Responsable : Youssef · Tâche 2 (board Trello)

À écrire :
- Classe Settings (dataclass frozen) : oracle_user, oracle_password, oracle_dsn, llm_model, llm_api_key, dossiers
- Objet unique `settings` importé par tous les modules
- Recopier depuis le guide de setup, étape 4

Fichier squelette : rien n'est encore implémenté ici.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    oracle_user: str = os.getenv("ORACLE_USER", "etics")
    oracle_password: str = os.getenv("ORACLE_PASSWORD", "")
    oracle_dsn: str = os.getenv("ORACLE_DSN", "localhost:1521/FREEPDB1")
    llm_model: str = os.getenv("LLM_MODEL", "")
    llm_api_key: str = os.getenv("NVIDIA_API_KEY", "")
    llm_base_url: str = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    raw_pdf_dir: Path = ROOT / os.getenv("RAW_PDF_DIR", "data/raw/pdf")
    staging_text_dir: Path = ROOT / os.getenv("STAGING_TEXT_DIR", "data/staging/text")
    upload_dir: Path = ROOT / os.getenv("UPLOAD_DIR", "data/uploads")
    chroma_dir: Path = ROOT / os.getenv("CHROMA_DIR", "data/chroma")


settings = Settings()
