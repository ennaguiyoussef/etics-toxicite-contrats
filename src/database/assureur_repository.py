"""ASSUREUR : get_or_create par nom.
Responsable : Youssef · Tâche 5
"""
import oracledb

from src.database._utlis import normaliser


def get_or_create_assureur(conn, nom_assureur: str) -> int:
    nom = normaliser(nom_assureur, "nom_assureur")
    cur = conn.cursor()

    cur.execute(
        "SELECT id_assureur FROM ASSUREUR WHERE UPPER(REPLACE(nom_assureur, UNISTR('\\2019'), '''')) = UPPER(:nom)",
        nom=nom,
    )
    row = cur.fetchone()
    if row:
        return row[0]

    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO ASSUREUR (nom_assureur) VALUES (:nom) "
        "RETURNING id_assureur INTO :id",
        nom=nom,
        id=id_var,
    )
    return int(id_var.getvalue()[0])