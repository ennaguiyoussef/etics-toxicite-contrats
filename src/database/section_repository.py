"""SECTION : arbre des sections d'une version.
Responsable : Youssef · Tâche 5
"""
import oracledb

from src.database.connection import fetch_all


def insert_section(conn, id_version: int, titre: str | None, niveau: int, ordre: int,
                   page_debut: int | None = None, page_fin: int | None = None,
                   id_section_parent: int | None = None) -> int:
    if niveau < 1:
        raise ValueError("niveau doit être >= 1")
    cur = conn.cursor()

    if id_section_parent is not None:
        cur.execute("SELECT id_version FROM SECTION WHERE id_section = :p", p=id_section_parent)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"section parente {id_section_parent} introuvable")
        if row[0] != id_version:
            raise ValueError("la section parente appartient à une autre version")

    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version) "
        "VALUES (:titre, :niveau, :ordre, :pd, :pf, :parent, :v) "
        "RETURNING id_section INTO :id",
        titre=titre, niveau=niveau, ordre=ordre, pd=page_debut, pf=page_fin,
        parent=id_section_parent, v=id_version, id=id_var,
    )
    return int(id_var.getvalue()[0])


def list_sections(conn, id_version: int) -> list[dict]:
    cur = conn.cursor()
    cur.execute(
        "SELECT id_section, titre, niveau, ordre, page_debut, page_fin, id_section_parent "
        "FROM SECTION "
        "START WITH id_section_parent IS NULL AND id_version = :v "
        "CONNECT BY PRIOR id_section = id_section_parent "
        "ORDER SIBLINGS BY ordre",
        v=id_version,
    )
    return fetch_all(cur)