"""GARANTIE : garanties et options d'un CP.
Responsable : Youssef · Tâche 5
"""
import oracledb

from src.database._utlis import normaliser
from src.database.connection import fetch_all

TYPES_GARANTIE = {"GARANTIE", "OPTION"}


def insert_garantie(conn, id_version: int, libelle: str,
                    type_garantie: str = "GARANTIE") -> int:
    libelle = normaliser(libelle, "libelle")
    type_garantie = type_garantie.strip().upper()
    if type_garantie not in TYPES_GARANTIE:
        raise ValueError(f"type_garantie inconnu : {type_garantie}")

    cur = conn.cursor()
    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO GARANTIE (libelle, type_garantie, id_version) "
        "VALUES (:l, :t, :v) RETURNING id_garantie INTO :id",
        l=libelle, t=type_garantie, v=id_version, id=id_var,
    )
    return int(id_var.getvalue()[0])


def list_garanties(conn, id_version: int) -> list[dict]:
    cur = conn.cursor()
    cur.execute(
        "SELECT id_garantie, libelle, type_garantie FROM GARANTIE "
        "WHERE id_version = :v ORDER BY type_garantie, id_garantie",
        v=id_version,
    )
    return fetch_all(cur)