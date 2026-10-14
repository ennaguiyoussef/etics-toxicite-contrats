"""PRODUIT : get_or_create par assureur et nom.
Responsable : Youssef · Tâche 5
"""
import oracledb

from src.database._utlis import normaliser


def get_or_create_produit(conn, id_assureur: int, nom_produit: str,
                          famille: str | None = None) -> int:
    nom = normaliser(nom_produit, "nom_produit")
    if famille is not None:
        famille = normaliser(famille, "famille").lower()
    cur = conn.cursor()

    # 1. Chercher : même assureur ET même nom (contrainte uq_produit)
    cur.execute(
        "SELECT id_produit FROM PRODUIT "
        "WHERE id_assureur = :id_assureur "
        "AND UPPER(REPLACE(nom_produit, UNISTR('\\2019'), '''')) = UPPER(:nom)",
        id_assureur=id_assureur,
        nom=nom,
    )
    row = cur.fetchone()
    if row:
        return row[0]

    # 2. Sinon créer
    id_var = cur.var(oracledb.NUMBER)
    cur.execute(
        "INSERT INTO PRODUIT (nom_produit, famille, id_assureur) "
        "VALUES (:nom, :famille, :id_assureur) "
        "RETURNING id_produit INTO :id",
        nom=nom,
        famille=famille,
        id_assureur=id_assureur,
        id=id_var,
    )
    return int(id_var.getvalue()[0])