"""Point d'entrée minimal pour tester /chat si le main.py est encore vide.
Si Amina a déjà développé son application, conserver son main.py et ajouter
uniquement l'import du router et app.include_router(chat_router).
"""
from fastapi import FastAPI
from src.api.chat_routes import router as chat_router

app = FastAPI(title='ETICS')
app.include_router(chat_router)


from __future__ import annotations

import itertools
import os
import re
from threading import Lock
from typing import Annotated, Any
from urllib.parse import urlsplit
from src.api.chat_routes import router as chat_router

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile as StarletteUploadFile

from src.report.matching import ClauseCG, ContratCP, selectionner_clauses_pertinentes
from src.report.scoring import (
    ClauseEvaluee,
    EvaluationToxicite,
    calculer_rapport_scoring,
)

MAX_PDF_BYTES = 25 * 1024 * 1024
DEMO_MODE = True


def _frontend_origins() -> list[str]:
    configured = os.getenv("FRONTEND_ORIGINS")
    origins = (
        [origin.strip() for origin in configured.split(",") if origin.strip()]
        if configured
        else ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"]
    )
    if not origins or "*" in origins:
        raise RuntimeError("FRONTEND_ORIGINS doit contenir des origines explicites, sans wildcard.")
    for origin in origins:
        parsed = urlsplit(origin)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
            raise RuntimeError(f"Origine frontend invalide dans FRONTEND_ORIGINS : {origin}")
    return origins


class QuestionChat(BaseModel):
    cp_id: str = Field(min_length=1)
    question: str = Field(min_length=1, max_length=4000)


class SelectionCG(BaseModel):
    cg_id: str = Field(min_length=1)


app = FastAPI(
    title="ETICS API",
    description="Passerelle FastAPI ETICS avec mode démo autonome en mémoire.",
    version="0.3.0",
)
app.include_router(chat_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_frontend_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

_lock = Lock()
_cp_counter = itertools.count(1)
_report_counter = itertools.count(1)
_contracts: dict[str, dict[str, Any]] = {}
_reports: dict[str, dict[str, Any]] = {}


@app.get("/health", summary="Vérifier la disponibilité de l’API")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "ETICS API"}


async def validate_pdf(file: UploadFile) -> bytes:
    content_type = (file.content_type or "").split(";", maxsplit=1)[0].strip().lower()
    if content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Le fichier doit être un PDF")
    content = await file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="Le fichier PDF dépasse la limite de 25 Mo")
    if b"%PDF-" not in content[:1024]:
        raise HTTPException(status_code=400, detail="Le contenu du fichier n’est pas un PDF valide")
    return content


def _metadata_from_filename(filename: str) -> tuple[str, str, list[str]]:
    normalized = filename.casefold()
    insurer = next((name for name in ("AXA", "Allianz", "Generali", "MAIF") if name.casefold() in normalized), "AXA")
    product = next((name for name, keys in (
        ("Auto", ("auto", "voiture", "vehicule")),
        ("Santé", ("sante", "mutuelle")),
        ("Vie", ("vie", "prevoyance")),
    ) if any(key in normalized for key in keys)), "Habitation")
    guarantees = {
        "Habitation": ["Vol", "Incendie", "Dégâts des eaux", "Responsabilité civile"],
        "Auto": ["Dommages tous accidents", "Vol", "Responsabilité civile"],
        "Santé": ["Soins courants", "Hospitalisation", "Optique"],
        "Vie": ["Décès", "Invalidité", "Incapacité"],
    }[product]
    return insurer, product, guarantees


@app.post("/api/v1/cp", summary="Importer les Conditions Particulières")
async def importer_cp(file: Annotated[UploadFile, File(...)]) -> dict[str, Any]:
    await validate_pdf(file)
    insurer, product, guarantees = _metadata_from_filename(file.filename or "contrat.pdf")
    with _lock:
        cp_id = f"CP-2026-{next(_cp_counter):03d}"
        _contracts[cp_id] = {
            "cp_id": cp_id,
            "filename": file.filename or "contrat.pdf",
            "assureur": insurer,
            "produit": product,
            "garanties": guarantees,
        }
    cg_id = f"CG-{insurer.upper()}-{product.upper()}-2025"
    return {
        "statut": "cg_requise",
        "cp_id": cp_id,
        "filename": file.filename or "contrat.pdf",
        "mode": "demo",
        "metadonnees": {
            "assureur": insurer,
            "type_assurance": product,
            "formule": "Confort Plus",
            "date_effet": "2026-01-01",
        },
        "garanties_souscrites": guarantees,
        "cg_recommandees": [{
            "cg_id": cg_id,
            "titre": f"Conditions Générales {product} 2025 — V2",
            "score_match": 0.98,
            "nb_pages": 42,
            "date_revision": "2025-01-15",
        }],
    }


async def _selection_from_request(request: Request) -> tuple[str, UploadFile | None]:
    content_type = request.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        try:
            selection = SelectionCG.model_validate(await request.json())
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Le corps doit contenir un cg_id valide") from exc
        return selection.cg_id, None
    if "multipart/form-data" in content_type:
        form = await request.form()
        cg_id = str(form.get("cg_id") or "").strip()
        file = form.get("file")
        if file is not None and not isinstance(file, StarletteUploadFile):
            file = None
        if not cg_id:
            cg_id = getattr(file, "filename", "") or "CG-DEMO"
        if file:
            await validate_pdf(file)
        return cg_id, file
    raise HTTPException(status_code=415, detail="Envoyez un JSON {cg_id} ou un formulaire multipart contenant un PDF")


def _build_demo_report(cp_id: str, cg_id: str) -> dict[str, Any]:
    policy = _contracts[cp_id]
    guarantees = policy["garanties"]
    general_texts = [
        ("g-01", "obligation", "L’assuré déclare le sinistre dans un délai de cinq jours ouvrés.", 5, EvaluationToxicite(T01_transparence=True), "Le délai est explicite, mais les modalités pratiques doivent être vérifiées."),
        ("g-02", "resiliation", "Chaque partie peut résilier le contrat selon les conditions prévues au présent article.", 7, EvaluationToxicite(), "La clause renvoie à des modalités détaillées dans le contrat."),
        ("g-03", "franchise", "Une franchise contractuelle est déduite de l’indemnité due.", 9, EvaluationToxicite(T01_transparence=True), "Le montant exact de la franchise dépend des conditions particulières."),
        ("g-04", "indemnisation", "L’indemnité est calculée selon la valeur de remplacement définie au contrat.", 11, EvaluationToxicite(), "Le calcul est renvoyé à la définition contractuelle."),
        ("g-05", "exclusion_generale", "Les exclusions générales s’appliquent à toutes les garanties souscrites.", 13, EvaluationToxicite(), "La portée des exclusions doit être lue avec chaque garantie."),
        ("g-06", "delai_carence", "Un délai de carence peut s’appliquer aux garanties désignées.", 15, EvaluationToxicite(T02_equite=True), "Les garanties et durées concernées sont à confirmer dans le contrat."),
    ]
    evaluations = [
        ("a-01", "garantie", 14, EvaluationToxicite(T01_transparence=True, T03_abusif=True), "Le délai de déclaration est susceptible de produire une déchéance sans tenir compte de la cause du retard."),
        ("a-02", "garantie", 18, EvaluationToxicite(T04_vulnerabilite=True), "La rédaction ne prévoit pas d’aménagement explicite pour une situation de vulnérabilité."),
        ("a-03", "garantie", 22, EvaluationToxicite(T02_equite=True), "Le mécanisme mérite une vérification au regard de son application réciproque."),
        ("a-04", "garantie", 25, EvaluationToxicite(T05_donnees=True), "Les destinataires et la durée de conservation des données ne sont pas précisés dans cet extrait."),
    ]
    clause_rows = [
        ClauseCG(id_clause=identifier, categorie=category, texte=text, nom_garantie=guarantees[index % len(guarantees)])
        for index, (identifier, category, text, page, _evaluation, _explanation) in enumerate(general_texts)
    ]
    clause_rows.extend(
        ClauseCG(id_clause=identifier, categorie=category, texte=f"Clause de garantie — {guarantees[index % len(guarantees)]}", nom_garantie=guarantees[index % len(guarantees)])
        for index, (identifier, category, _page, _evaluation, _explanation) in enumerate(evaluations)
    )
    selected_ids = {row.id_clause for row in selectionner_clauses_pertinentes(
        clause_rows,
        ContratCP(id_cp=cp_id, assureur=policy["assureur"], garanties_souscrites=guarantees),
    )}
    scored: list[ClauseEvaluee] = []
    for identifier, category, text, page, evaluation, explanation in general_texts:
        if identifier in selected_ids:
            scored.append(ClauseEvaluee(
                id_clause=identifier,
                categorie=category,
                texte_extrait=text,
                num_page=page,
                evaluation=evaluation,
                justification=explanation,
            ))
    for identifier, category, page, evaluation, explanation in evaluations:
        if identifier in selected_ids:
            scored.append(ClauseEvaluee(
                id_clause=identifier,
                categorie=category,
                texte_extrait="L’assuré doit déclarer tout sinistre dans les délais indiqués, sous peine de limitation de la garantie.",
                num_page=page,
                evaluation=evaluation,
                justification=explanation,
            ))

    # 2 priority clauses out of 10 yields a deterministic MODERE demo report.
    result = calculer_rapport_scoring(scored)
    report = result.model_dump(mode="json")
    report["mode"] = "demo"
    report["cp_id"] = cp_id
    report["cg_id"] = cg_id
    report["limites"].append("Données de démonstration générées localement ; elles ne proviennent pas du contrat fourni.")
    return report


@app.post("/api/v1/cp/{cp_id}/cg", summary="Associer une CG et lancer l’analyse")
async def importer_cg(cp_id: str, request: Request) -> dict[str, str]:
    if cp_id not in _contracts:
        raise HTTPException(status_code=404, detail="Contrat CP introuvable dans cette session API.")
    cg_id, _file = await _selection_from_request(request)
    if not cg_id.strip():
        raise HTTPException(status_code=400, detail="Identifiant CG invalide")
    with _lock:
        rapport_id = f"RAP-2026-{next(_report_counter):03d}"
        _reports[rapport_id] = _build_demo_report(cp_id, cg_id)
    return {"statut": "succes", "rapport_id": rapport_id, "mode": "demo"}


@app.get("/api/v1/rapport/{rapport_id}", summary="Récupérer un rapport d’analyse")
async def obtenir_rapport(rapport_id: str) -> dict[str, Any]:
    report = _reports.get(rapport_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Rapport introuvable ; lancez d’abord une analyse.")
    return report


@app.get("/api/v1/stats/analytics", summary="Récupérer les statistiques agrégées")
async def obtenir_analytics() -> dict[str, Any]:
    insurers = ["AXA", "Allianz", "Generali", "MAIF"]
    products = ["Habitation", "Auto", "Santé", "Vie"]
    priority_by_product = {"Habitation": 18, "Auto": 14, "Santé": 11, "Vie": 9}
    clauses_by_insurer = [
        {"assureur": insurer, "produit": product, "prioritaires": priority_by_product[product] + index * 2, "total": 100 + index * 12}
        for index, insurer in enumerate(insurers)
        for product in products
    ]
    counts = {"T01": 24, "T02": 18, "T03": 31, "T04": 12, "T05": 16, "T06": 7}
    criteria = [
        {"critere": criterion, "label": label, "oui": count + index * 2, "assureur": insurer, "produit": product}
        for index, (criterion, label, count) in enumerate([
            ("T01", "Transparence", counts["T01"]), ("T02", "Équité", counts["T02"]),
            ("T03", "Abusif", counts["T03"]), ("T04", "Vulnérabilité", counts["T04"]),
            ("T05", "Données", counts["T05"]), ("T06", "Discrimination", counts["T06"]),
        ])
        for insurer in insurers for product in products
    ]
    anomalies = [
        {"theme": product, "anomalies": count, "assureur": insurer, "produit": product}
        for insurer in insurers
        for product, count in zip(products, (42, 31, 24, 17))
    ]
    return {
        "mode": "demo",
        "clauses_par_assureur": clauses_by_insurer,
        "signaux_par_critere": criteria,
        "anomalies_par_theme": anomalies,
    }


@app.post("/api/v1/chat", summary="Interroger l’assistant contractuel")
async def interroger_chat(question: QuestionChat) -> dict[str, Any]:
    contract = _contracts.get(question.cp_id)
    if contract is None:
        raise HTTPException(status_code=404, detail="Contrat introuvable pour cette conversation.")
    q = re.sub(r"\s+", " ", question.question).strip().casefold()
    if any(term in q for term in ("fuite", "eau", "cave", "dégât", "degat")):
        answer = (
            "En mode démonstration, la garantie dégâts des eaux est présentée comme incluse dans le contrat "
            "Habitation. La prise en charge d’une fuite en cave dépend des exclusions, franchises et conditions exactes ; "
            "vérifiez-les avant de conclure que le dommage est couvert."
        )
        citation = {"source": "CG (exemple démo)", "article": "Article 5.1 — Dégâts des eaux", "page": 18}
    else:
        answer = (
            f"Pour le contrat {contract['cp_id']}, consultez la garantie concernée et ses exclusions. "
            "Cette réponse est un exemple de démonstration et ne remplace pas la lecture des documents contractuels."
        )
        citation = {"source": "CG (exemple démo)", "article": "Article 4.2 — Étendue des garanties", "page": 12}
    return {"mode": "demo", "reponse": answer, "citations": [citation]}