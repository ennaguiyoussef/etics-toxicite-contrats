"""Acces a la table ANALYSES_TOXICITE (INSERT uniquement : l'historique n'est jamais ecrase)."""
from src.database.connection import fetch_all, get_connection

_INSERT = """
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES (:id_clause, :toxique, :categorie_toxicite, :raison, :modele, :version_prompt)
"""


def insert_analysis(id_clause: str, toxique: bool, categorie_toxicite: str | None,
                    raison: str, modele: str, version_prompt: str) -> None:
    with get_connection() as conn:
        conn.cursor().execute(_INSERT, {
            "id_clause": id_clause,
            "toxique": 1 if toxique else 0,
            "categorie_toxicite": categorie_toxicite,
            "raison": raison,
            "modele": modele,
            "version_prompt": version_prompt,
        })


def get_latest_analyses() -> list[dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM V_DERNIERE_ANALYSE")
        return fetch_all(cur)


def get_analysis_history(id_clause: str) -> list[dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM ANALYSES_TOXICITE WHERE id_clause = :id ORDER BY date_analyse DESC", id=id_clause)
        return fetch_all(cur)
