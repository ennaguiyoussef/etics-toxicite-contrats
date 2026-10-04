"""Backend FastAPI : seule couche que React appelle (React ne voit jamais Oracle).
Lancer : uvicorn src.api.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import ROOT
from src.database.connection import fetch_all, get_connection

app = FastAPI(title="ETICS - Toxicite des contrats")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])


def _run_sql_file(name: str) -> list[dict]:
    sql = (ROOT / "sql/analytics" / name).read_text(encoding="utf-8")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql)
        return fetch_all(cur)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats/toxicity-by-insurer")
def toxicity_by_insurer():
    return _run_sql_file("toxicity_by_insurer.sql")


@app.get("/stats/toxicity-by-category")
def toxicity_by_category():
    return _run_sql_file("toxicity_by_category.sql")
