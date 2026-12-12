"""Tâche 6 — recherche sémantique limitée à la version CG du rapport."""


def retrieve_clauses(question: str, id_version_cg: int, k: int = 5, *, collection=None) -> list[dict]:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("La question est vide.")
    if type(id_version_cg) is not int or id_version_cg <= 0:
        raise ValueError("Une version CG valide est obligatoire.")
    if type(k) is not int or not 1 <= k <= 20:
        raise ValueError("k doit être compris entre 1 et 20.")
    from src.rag.indexer import search_clauses

    results = search_clauses(question.strip(), top_k=k,
                             id_version=id_version_cg, collection=collection)
    # Défense supplémentaire : aucune clause d'une autre version ne sort.
    return [r for r in results
            if r.get('metadata', {}).get('id_version') == id_version_cg
            and isinstance(r.get('texte'), str) and r['texte'].strip()][:k]
