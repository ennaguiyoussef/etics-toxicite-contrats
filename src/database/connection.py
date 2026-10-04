"""Connexion Oracle : seul point d'entree vers la base (separation des responsabilites)."""
from contextlib import contextmanager

import oracledb

from config.settings import settings

# Les CLOB sont renvoyes comme des str Python (pas des objets LOB).
oracledb.defaults.fetch_lobs = False


@contextmanager
def get_connection():
    """Ouvre une connexion, commit si tout va bien, rollback sinon."""
    conn = oracledb.connect(
        user=settings.oracle_user,
        password=settings.oracle_password,
        dsn=settings.oracle_dsn,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_all(cursor) -> list[dict]:
    """Convertit le resultat d'un curseur en liste de dictionnaires (cles en minuscules)."""
    columns = [c[0].lower() for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]
