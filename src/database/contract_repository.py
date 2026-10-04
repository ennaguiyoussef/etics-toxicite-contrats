"""Acces a la table CONTRATS."""
from src.database.connection import fetch_all, get_connection

_UPSERT = """
MERGE INTO CONTRATS t
USING (SELECT :id_contrat AS id_contrat, :compagnie_assurance AS compagnie_assurance,
              :type_contrat AS type_contrat, :numero_police AS numero_police,
              :date_effet AS date_effet, :date_expiration AS date_expiration,
              :duree_contrat AS duree_contrat, :montant_prime AS montant_prime,
              :nom_assure AS nom_assure FROM dual) s
ON (t.id_contrat = s.id_contrat)
WHEN MATCHED THEN UPDATE SET
    t.compagnie_assurance = s.compagnie_assurance, t.type_contrat = s.type_contrat,
    t.numero_police = s.numero_police, t.date_effet = s.date_effet,
    t.date_expiration = s.date_expiration, t.duree_contrat = s.duree_contrat,
    t.montant_prime = s.montant_prime, t.nom_assure = s.nom_assure
WHEN NOT MATCHED THEN INSERT
    (id_contrat, compagnie_assurance, type_contrat, numero_police, date_effet,
     date_expiration, duree_contrat, montant_prime, nom_assure)
VALUES
    (s.id_contrat, s.compagnie_assurance, s.type_contrat, s.numero_police, s.date_effet,
     s.date_expiration, s.duree_contrat, s.montant_prime, s.nom_assure)
"""


def upsert_contract(contract: dict) -> None:
    """Insere ou met a jour un contrat (un meme PDF depose deux fois ne cree pas de doublon)."""
    with get_connection() as conn:
        conn.cursor().execute(_UPSERT, contract)


def get_contract(id_contrat: str) -> dict | None:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM CONTRATS WHERE id_contrat = :id", id=id_contrat)
        rows = fetch_all(cur)
        return rows[0] if rows else None


def contract_exists(id_contrat: str) -> bool:
    return get_contract(id_contrat) is not None
