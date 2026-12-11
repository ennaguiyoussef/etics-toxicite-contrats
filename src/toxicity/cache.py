"""Cache des analyses de toxicité ETICS.

Responsable : Imane — Tâche 5.

Une CG est réutilisable si toutes ses clauses disposent
d'une analyse compatible avec sa version documentaire,
le modèle LLM et la version du prompt.

Aucun appel LLM, INSERT, UPDATE ou DELETE.
"""

import re

from config.settings import settings
from src.database import (
    document_repository,
    clause_repository,
)
from src.toxicity import classifier


def is_cg_reusable(conn, id_version_cg: int) -> bool:
    """Vérifie si toutes les analyses d'une CG sont réutilisables.

    La connexion Oracle est fournie par l'appelant.

    Returns:
        True : toutes les clauses disposent d'une analyse
        compatible.

        False : document non éligible, configuration absente
        ou analyses manquantes.

    Les erreurs Oracle sont propagées à l'appelant.
    """

    # 1. Vérification de l'identifiant.

    if type(id_version_cg) is not int or id_version_cg <= 0:
        return False

    # 2. Vérification du modèle et du prompt actifs.

    modele = settings.llm_model
    version_prompt = classifier.PROMPT_VERSION

    if not isinstance(modele, str) or not modele.strip():
        return False

    if (
        not isinstance(version_prompt, str)
        or not version_prompt.strip()
    ):
        return False

    # 3. Vérification du document.

    version = document_repository.get_version(
        conn,
        id_version_cg,
    )

    if version is None:
        return False

    if version.get("type_document") != "CG":
        return False

    # 4. Vérification du hash documentaire.

    hash_contenu = version.get("hash_contenu")

    if not isinstance(hash_contenu, str):
        return False

    if not re.fullmatch(
        r"[0-9a-fA-F]{64}",
        hash_contenu,
    ):
        return False

    # 5. Vérification des clauses de cette version.

    clauses = clause_repository.list_clauses(
        conn,
        id_version_cg,
    )

    if not clauses:
        return False

    # Réutiliser le contrôle du périmètre du classifier.
    # Le cache ne doit pas contourner ce contrôle.

    try:
        for clause in clauses:
            classifier._verifier_clause(clause)

    except classifier.ToxicityAnalysisError:
        return False

    # 6. Recherche des analyses manquantes.

    pending = (
        clause_repository.list_clauses_sans_analyse(
            conn,
            id_version_cg,
            modele,
            version_prompt,
        )
    )

    # 7. Toutes les clauses doivent être analysées.

    return len(pending) == 0
