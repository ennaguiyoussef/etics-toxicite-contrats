"""
Empreinte SHA-256 d'un fichier (hash_contenu).

Responsable : Youssef · Tâche 6 (board Trello)
"""

import hashlib
from pathlib import Path

_CHUNK_SIZE = 65536


def compute_file_hash(pdf_path: str | Path) -> str:
    """Calcule l'empreinte SHA-256 (64 caractères hexadécimaux en minuscules) d'un fichier."""
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    if path.stat().st_size == 0:
        raise ValueError(f"Le fichier est vide : {path}")

    digest = hashlib.sha256()
    with path.open("rb") as fichier:
        while chunk := fichier.read(_CHUNK_SIZE):
            digest.update(chunk)

    return digest.hexdigest()
