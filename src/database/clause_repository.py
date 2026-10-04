"""Acces a la table CLAUSES."""
from src.database.connection import fetch_all, get_connection

_UPSERT = """
MERGE INTO CLAUSES t
USING (SELECT :id_clause AS id_clause, :id_contrat AS id_contrat,
              :article_reference AS article_reference, :categorie AS categorie,
              :texte_original AS texte_original FROM dual) s
ON (t.id_clause = s.id_clause)
WHEN MATCHED THEN UPDATE SET
    t.article_reference = s.article_reference, t.categorie = s.categorie,
    t.texte_original = s.texte_original
WHEN NOT MATCHED THEN INSERT
    (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES
    (s.id_clause, s.id_contrat, s.article_reference, s.categorie, s.texte_original)
"""


def upsert_clauses(id_contrat: str, clauses: list[dict]) -> None:
    rows = [{**c, "id_contrat": id_contrat} for c in clauses]
    with get_connection() as conn:
        conn.cursor().executemany(_UPSERT, rows)


def get_clauses_without_analysis(limit: int = 10) -> list[dict]:
    """File d'attente de l'Etape 3 : clauses jamais analysees."""
    sql = """
    SELECT c.id_clause, c.id_contrat, c.article_reference, c.categorie, c.texte_original
    FROM CLAUSES c
    WHERE NOT EXISTS (SELECT 1 FROM ANALYSES_TOXICITE a WHERE a.id_clause = c.id_clause)
    ORDER BY c.id_clause
    FETCH FIRST :n ROWS ONLY
    """
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, n=limit)
        return fetch_all(cur)


def get_all_clauses() -> list[dict]:
    """Utilise par l'indexeur RAG (Etape 4)."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id_clause, id_contrat, article_reference, categorie, texte_original FROM CLAUSES")
        return fetch_all(cur)
