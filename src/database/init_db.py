"""Construit le schéma Oracle. Usage :
    python -m src.database.init_db            # crée tables, vues et critères
    python -m src.database.init_db --reset    # supprime tout puis recrée
"""
import argparse
import re
from pathlib import Path

from config.settings import ROOT
from src.database.connection import get_connection

DDL_ORDER = [
    "create_referentiel.sql",
    "create_documents.sql",
    "create_analyses.sql",
    "create_rapports.sql",
    "create_views.sql",
]


def split_statements(sql: str) -> list[str]:
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    parts = re.split(r";[ \t]*(?:\n|$)", "\n".join(lines))
    return [p.strip() for p in parts if p.strip()]


def run_file(cursor, path: Path, ignore_errors: bool = False) -> None:
    for statement in split_statements(path.read_text(encoding="utf-8")):
        try:
            cursor.execute(statement)
        except Exception as exc:
            if not ignore_errors:
                raise
            print(f"  (ignoré) {str(exc).splitlines()[0]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="supprime le schéma avant de le recréer")
    args = parser.parse_args()

    with get_connection() as conn:
        cur = conn.cursor()
        if args.reset:
            print("-> drop_all.sql")
            run_file(cur, ROOT / "sql/ddl/drop_all.sql", ignore_errors=True)
        for name in DDL_ORDER:
            print(f"-> {name}")
            run_file(cur, ROOT / "sql/ddl" / name)
        print("-> seed_criteres.sql")
        run_file(cur, ROOT / "sql/seed/seed_criteres.sql")
    print("Schéma prêt : 13 tables, 2 vues, 6 critères.")


if __name__ == "__main__":
    main()