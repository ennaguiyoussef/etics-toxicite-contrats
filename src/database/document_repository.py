"""DOCUMENT, DOCUMENT_VERSION, RELATION_DOCUMENT ; recherche d'une CG.
Responsable : Youssef · Tâche 5
"""
from datetime import date

import oracledb

from src.database._utlis import normaliser, sql_norm
from src.database.connection import fetch_all

TYPES_DOCUMENT = {"CP", "CG", "AVENANT", "ANNEXE", "NOTICE"}
TYPES_RELATION = {"SE_REFERE_A", "MODIFIE", "ANNEXE_DE"}

_COLONNES_VERSION = """
    v.id_version, v.id_document, d.type_document, d.reference,
    v.numero_version, v.date_effet, v.hash_contenu, v.date_depot, d.id_produit
"""


# ---------- 1. Ce PDF est-il déjà en base ? ----------

def find_version_by_hash(conn, hash_contenu: str) -> dict | None:
    cur = conn.cursor()
    cur.execute(
        f"SELECT {_COLONNES_VERSION} "
        "FROM DOCUMENT_VERSION v JOIN DOCUMENT d ON d.id_document = v.id_document "
        "WHERE v.hash_contenu = :h",
        h=hash_contenu.lower(),
    )
    rows = fetch_all(cur)
    return rows[0] if rows else None


def get_version(conn, id_version: int) -> dict | None:
    cur = conn.cursor()
    cur.execute(
        f"SELECT {_COLONNES_VERSION} "
        "FROM DOCUMENT_VERSION v JOIN DOCUMENT d ON d.id_document = v.id_document "
        "WHERE v.id_version = :id",
        id=id_version,
    )
    rows = fetch_all(cur)
    return rows[0] if rows else None


# ---------- 2. Enregistrer une nouvelle version ----------

def _get_or_create_document(cur, id_produit: int, type_document: str,
                            reference: str | None) -> int:
    if reference is None:
        cur.execute(
            "SELECT id_document FROM DOCUMENT "
            "WHERE id_produit = :p AND type_document = :t AND reference IS NULL",
            p=id_produit, t=type_document,
        )
    else:
        cur.execute(
            "SELECT id_document FROM DOCUMENT "
            f"WHERE id_produit = :p AND type_document = :t AND {sql_norm('reference')} = UPPER(:r)",
            p=id_produit, t=type_document, r=reference,
        )
    row = cur.fetchone()
    if row:
        return row[0]

    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO DOCUMENT (type_document, reference, id_produit) "
        "VALUES (:t, :r, :p) RETURNING id_document INTO :id",
        t=type_document, r=reference, p=id_produit, id=id_var,
    )
    return int(id_var.getvalue()[0])


def create_version(conn, id_produit: int, type_document: str, hash_contenu: str,
                   reference: str | None = None, numero_version: str | None = None,
                   date_effet: date | None = None) -> int:
    type_document = type_document.upper()
    if type_document not in TYPES_DOCUMENT:
        raise ValueError(f"type_document inconnu : {type_document}")
    if len(hash_contenu) != 64:
        raise ValueError("hash_contenu doit être un SHA-256 (64 caractères)")
    if reference is not None:
        reference = normaliser(reference, "reference")

    cur = conn.cursor()
    id_document = _get_or_create_document(cur, id_produit, type_document, reference)

    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO DOCUMENT_VERSION (numero_version, date_effet, hash_contenu, id_document) "
        "VALUES (:n, :d, :h, :doc) RETURNING id_version INTO :id",
        n=numero_version, d=date_effet, h=hash_contenu.lower(), doc=id_document, id=id_var,
    )
    return int(id_var.getvalue()[0])


# ---------- 3. Trouver la CG d'un produit ----------

def find_cg(conn, id_produit: int, reference: str | None = None,
            numero_version: str | None = None) -> list[dict]:
    sql = (
        f"SELECT {_COLONNES_VERSION} "
        "FROM DOCUMENT_VERSION v JOIN DOCUMENT d ON d.id_document = v.id_document "
        "WHERE d.type_document = 'CG' AND d.id_produit = :p"
    )
    params = {"p": id_produit}
    if reference is not None:
        sql += f" AND {sql_norm('d.reference')} = UPPER(:r)"
        params["r"] = normaliser(reference, "reference")
    if numero_version is not None:
        sql += " AND v.numero_version = :n"
        params["n"] = numero_version
    sql += " ORDER BY v.date_effet DESC NULLS LAST, v.date_depot DESC"

    cur = conn.cursor()
    cur.execute(sql, params)
    return fetch_all(cur)


# ---------- 4. Relier un CP à sa CG ----------

def link_versions(conn, id_version_source: int, id_version_cible: int,
                  type_relation: str = "SE_REFERE_A") -> None:
    if type_relation not in TYPES_RELATION:
        raise ValueError(f"type_relation inconnu : {type_relation}")
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO RELATION_DOCUMENT (id_version_source, id_version_cible, type_relation) "
        "VALUES (:s, :c, :t)",
        s=id_version_source, c=id_version_cible, t=type_relation,
    )


def get_cg_of_cp(conn, id_version_cp: int) -> int | None:
    cur = conn.cursor()
    cur.execute(
        "SELECT r.id_version_cible "
        "FROM RELATION_DOCUMENT r "
        "JOIN DOCUMENT_VERSION v ON v.id_version = r.id_version_cible "
        "JOIN DOCUMENT d ON d.id_document = v.id_document "
        "WHERE r.id_version_source = :cp "
        "AND r.type_relation = 'SE_REFERE_A' AND d.type_document = 'CG' "
        "ORDER BY v.date_depot DESC "
        "FETCH FIRST 1 ROWS ONLY",
        cp=id_version_cp,
    )
    row = cur.fetchone()
    return row[0] if row else None