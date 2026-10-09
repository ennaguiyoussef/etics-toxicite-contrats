"""
Connexion Oracle (commit/rollback automatiques).

Responsable : Youssef · Tâche 3 (board Trello)

"""

from contextlib import contextmanager

import oracledb

from config.settings import settings

# Les colonnes CLOB reviennent comme du texte Python, pas comme des objets LOB.
oracledb.defaults.fetch_lobs = False


@contextmanager
def get_connection():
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
    columns = [c[0].lower() for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]