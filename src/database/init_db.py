"""Cree le schema Oracle (3 tables + vue). Usage :

    python -m src.database.init_db            # cree le schema
    python -m src.database.init_db --seed     # + donnees fictives
    python -m src.database.init_db --reset    # supprime puis recree (developpement)

Les instructions SQL doivent se terminer par ';' en fin de ligne.
"""
import argparse
import re
from pathlib import Path

from config.settings import ROOT
from src.database.connection import get_connection

DDL_ORDER = ["create_contrats.sql", "create_clauses.sql", "create_analyses.sql", "create_views.sql"]


def split_statements(sql: str) -> list[str]:
    lines = [ln for ln in sql.splitlines() if not ln.strip().startswith("--")]
    parts = re.split(r";[ \t]*(?:\n|$)", "\n".join(lines))
    return [p.strip() for p in parts if p.strip()]


def run_file(cursor, path: Path, ignore_errors: bool = False) -> None:
    for stmt in split_statements(path.read_text(encoding="utf-8")):
        try:
            cursor.execute(stmt)
        except Exception as exc:  # noqa: BLE001
            if not ignore_errors:
                raise
            print(f"  (ignore) {str(exc).splitlines()[0]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true", help="insere des donnees fictives")
    parser.add_argument("--reset", action="store_true", help="supprime le schema avant de le recreer")
    args = parser.parse_args()

    with get_connection() as conn:
        cur = conn.cursor()
        if args.reset:
            run_file(cur, ROOT / "sql/ddl/drop_all.sql", ignore_errors=True)
        for name in DDL_ORDER:
            print(f"-> {name}")
            run_file(cur, ROOT / "sql/ddl" / name)
        if args.seed:
            print("-> seed_samples.sql")
            run_file(cur, ROOT / "sql/seed/seed_samples.sql")
    print("Schema pret.")


if __name__ == "__main__":
    main()
