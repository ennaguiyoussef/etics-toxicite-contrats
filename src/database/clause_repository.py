"""CLAUSE : insertion, lecture par version, clauses sans analyse.
Responsable : Youssef · Tâche 5
"""
import oracledb

from src.database.connection import fetch_all

THEMES = {"garanties", "exclusions", "resiliation", "franchise",
          "obligations", "indemnisation", "delai_de_carence", "autre"}

_SELECT_CLAUSES = """
    SELECT c.id_clause, c.reference, c.texte, c.theme, c.ordre,
           s.id_section, s.titre AS titre_section, s.page_debut
    FROM CLAUSE c
    JOIN SECTION s ON s.id_section = c.id_section
    WHERE s.id_version = :v
"""
_ORDRE_LECTURE = " ORDER BY s.page_debut NULLS LAST, s.id_section, c.ordre"


def insert_clause(conn, id_section: int, texte: str, theme: str, ordre: int,
                  reference: str | None = None) -> int:
    if texte is None or not texte.strip():
        raise ValueError("texte de clause vide")
    theme = theme.strip().lower()
    if theme not in THEMES:
        raise ValueError(f"thème inconnu : {theme} (attendu : {sorted(THEMES)})")

    cur = conn.cursor()
    cur.setinputsizes(texte=oracledb.DB_TYPE_CLOB)
    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section) "
        "VALUES (:ref, :texte, :theme, :ordre, :s) RETURNING id_clause INTO :id",
        ref=reference, texte=texte.strip(), theme=theme, ordre=ordre, s=id_section, id=id_var,
    )
    return int(id_var.getvalue()[0])


def list_clauses(conn, id_version: int) -> list[dict]:
    cur = conn.cursor()
    cur.execute(_SELECT_CLAUSES + _ORDRE_LECTURE, v=id_version)
    return fetch_all(cur)


def list_clauses_sans_analyse(conn, id_version: int, modele: str,
                              version_prompt: str) -> list[dict]:
    cur = conn.cursor()
    cur.execute(
        _SELECT_CLAUSES
        + " AND NOT EXISTS ("
          "   SELECT 1 FROM ANALYSE_TOXICITE a"
          "   WHERE a.id_clause = c.id_clause"
          "   AND a.modele = :m AND a.version_prompt = :p)"
        + _ORDRE_LECTURE,
        v=id_version, m=modele, p=version_prompt,
    )
    return fetch_all(cur)