"""Tests des requêtes analytiques (sql/analytics) contre la base Oracle locale.
Responsable : Youssef · Tâche 7
Prérequis : python -m src.database.init_db --reset --seed
"""
import oracledb
import pytest

from config.settings import ROOT, settings
from src.database.analysis_repository import CODES, save_analyse
from src.database.connection import fetch_all


@pytest.fixture
def conn():
    c = oracledb.connect(
        user=settings.oracle_user,
        password=settings.oracle_password,
        dsn=settings.oracle_dsn,
    )
    yield c
    c.rollback()
    c.close()


def _run_analytics_sql(conn, filename: str) -> list[dict]:
    sql_path = ROOT / "sql" / "analytics" / filename
    lines = [
        line for line in sql_path.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("--")
    ]
    sql = "\n".join(lines).strip().rstrip(";").strip()
    cur = conn.cursor()
    cur.execute(sql)
    return fetch_all(cur)


def _clause_id(conn, reference: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id_clause FROM CLAUSE WHERE reference = :r", r=reference)
    row = cur.fetchone()
    assert row is not None, f"Clause introuvable dans le seed : {reference}"
    return row[0]


def _evals(**oui) -> dict[str, tuple[str, str | None]]:
    return {code: ("OUI", oui[code]) if code in oui else ("NON", None) for code in CODES}


def test_toxicity_by_insurer_sur_seed(conn):
    rows = _run_analytics_sql(conn, "toxicity_by_insurer.sql")
    assert len(rows) >= 1

    expected_cols = {
        "id_assureur",
        "nom_assureur",
        "id_produit",
        "nom_produit",
        "famille",
        "nb_clauses_total",
        "nb_clauses_analysees",
        "nb_clauses_prioritaires",
        "nb_clauses_a_surveiller",
        "nb_clauses_sans_signal",
        "part_prioritaires_pct",
        "score_moyen",
    }
    assert expected_cols.issubset(rows[0].keys())

    sanlam = [
        r for r in rows
        if r["nom_assureur"] == "Sanlam Maroc" and r["nom_produit"] == "Assur’Auto"
    ]
    assert len(sanlam) == 1
    row = sanlam[0]

    assert row["nb_clauses_total"] == 22
    assert row["nb_clauses_analysees"] == 19
    assert (
        row["nb_clauses_prioritaires"]
        + row["nb_clauses_a_surveiller"]
        + row["nb_clauses_sans_signal"]
        == row["nb_clauses_analysees"]
    )
    assert float(row["part_prioritaires_pct"]) == pytest.approx(
        round(100 * row["nb_clauses_prioritaires"] / row["nb_clauses_analysees"], 2)
    )


def test_toxicity_by_criterion_sur_seed(conn):
    rows = _run_analytics_sql(conn, "toxicity_by_criterion.sql")
    assert [r["code"] for r in rows] == ["T01", "T02", "T03", "T04", "T05", "T06"]

    expected_cols = {"code", "libelle", "nb_clauses_evaluees", "nb_oui", "nb_non", "part_oui_pct"}
    for row in rows:
        assert expected_cols.issubset(row.keys())
        assert row["nb_clauses_evaluees"] == 19
        assert row["nb_oui"] + row["nb_non"] == 19
        assert float(row["part_oui_pct"]) == pytest.approx(
            round(100 * row["nb_oui"] / row["nb_clauses_evaluees"], 2)
        )


def test_toxicity_by_theme_sur_seed(conn):
    rows = _run_analytics_sql(conn, "toxicity_by_theme.sql")
    assert len(rows) >= 1

    expected_cols = {
        "theme",
        "nb_clauses_total",
        "nb_clauses_analysees",
        "nb_clauses_prioritaires",
        "nb_clauses_a_surveiller",
        "nb_clauses_sans_signal",
        "part_prioritaires_pct",
        "score_moyen",
    }
    assert expected_cols.issubset(rows[0].keys())

    assert sum(r["nb_clauses_total"] for r in rows) == 22
    assert sum(r["nb_clauses_analysees"] for r in rows) == 19

    for row in rows:
        assert (
            row["nb_clauses_prioritaires"]
            + row["nb_clauses_a_surveiller"]
            + row["nb_clauses_sans_signal"]
            == row["nb_clauses_analysees"]
        )
        if row["nb_clauses_analysees"] > 0:
            assert float(row["part_prioritaires_pct"]) == pytest.approx(
                round(100 * row["nb_clauses_prioritaires"] / row["nb_clauses_analysees"], 2)
            )
        else:
            assert float(row["part_prioritaires_pct"]) == 0.0


def test_analytics_prend_uniquement_la_derniere_analyse(conn):
    avant = _run_analytics_sql(conn, "toxicity_by_insurer.sql")[0]
    id_clause = _clause_id(conn, "SAN-AUTO TIV-11-a")

    save_analyse(conn, id_clause, "test-modele", "v2", _evals())

    apres = _run_analytics_sql(conn, "toxicity_by_insurer.sql")[0]
    assert apres["nb_clauses_analysees"] == avant["nb_clauses_analysees"] == 19
    assert apres["nb_clauses_prioritaires"] == avant["nb_clauses_prioritaires"] - 1
    assert apres["nb_clauses_sans_signal"] == avant["nb_clauses_sans_signal"] + 1


def test_sujet_sensible_t04_rend_clause_prioritaire(conn):
    avant = _run_analytics_sql(conn, "toxicity_by_insurer.sql")[0]
    id_clause = _clause_id(conn, "SAN-AUTO 6.3 (R8)")

    save_analyse(
        conn,
        id_clause,
        "test-modele",
        "v1",
        _evals(T04="Pénalise une personne vulnérable."),
    )

    apres = _run_analytics_sql(conn, "toxicity_by_insurer.sql")[0]
    assert apres["nb_clauses_analysees"] == avant["nb_clauses_analysees"] + 1
    assert apres["nb_clauses_prioritaires"] == avant["nb_clauses_prioritaires"] + 1
