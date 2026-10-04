"""Configuration centrale : lit le fichier .env a la racine du depot."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
# class Settings:
#     oracle_user: str = os.getenv("ORACLE_USER", "etics")
#     oracle_password: str = os.getenv("ORACLE_PASSWORD", "")
#     oracle_dsn: str = os.getenv("ORACLE_DSN", "localhost:1521/FREEPDB1")
#     raw_pdf_dir: Path = ROOT / os.getenv("RAW_PDF_DIR", "data/raw/pdf")
#     staging_text_dir: Path = ROOT / os.getenv("STAGING_TEXT_DIR", "data/staging/text")
#     chroma_dir: Path = ROOT / os.getenv("CHROMA_DIR", "data/chroma")
#     llm_model: str = os.getenv("LLM_MODEL", "")
#     llm_api_key: str = os.getenv("LLM_API_KEY", "")


# settings = Settings()
