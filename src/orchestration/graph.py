"""Orchestration LangGraph des modes corpus et CP. Aucun traitement métier dans les nœuds."""
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from src.orchestration import workflow as w


class CorpusState(TypedDict, total=False):
    mode: str
    id_cp: int
    cg_incertaine: bool
    pdf_path: str | Path
    identite: dict | None
    doc: dict
    connu: dict | None
    id_cg: int | None
    reutilisable: bool
    cas: str
    resultat: Any


def ingestion(state: CorpusState):
    return {"doc": w.ingest.ingest_pdf(state["pdf_path"])}


def apres_ingestion(state: CorpusState):
    return "preparation_cp" if state["mode"] == "cp" else "recherche"


def preparation_cp(state: CorpusState):
    prepared = w._preparer_cp(state["doc"])
    if isinstance(prepared, w.ResultatParcours):
        return {"resultat": prepared}
    id_cp, id_cg, incertaine = prepared
    return {"id_cp": id_cp, "id_cg": id_cg, "cg_incertaine": incertaine}


def apres_cp(state: CorpusState):
    if state.get("resultat") is not None:
        return "fin"
    return "cache"


def recherche(state: CorpusState):
    _, connu, id_cg = w._chercher_cg_deposee(state["doc"])
    return {"connu": connu, "id_cg": id_cg}


def apres_recherche(state: CorpusState):
    return "cache" if state["id_cg"] is not None else "classification"


def classification(state: CorpusState):
    return {"identite": w._classifier_cg_deposee(
        state["doc"], state["connu"], state.get("identite"))}


def structuration(state: CorpusState):
    sections = w._extraire_structure(state["doc"]["texte"])
    return {"id_cg": w._persister_cg_deposee(
        state["doc"], None, state["connu"], state["identite"], sections)}


def cache(state: CorpusState):
    return {"reutilisable": w._cg_reutilisable(state["id_cg"])}


def apres_cache(state: CorpusState):
    return "reutilisation" if state["reutilisable"] else "toxicite"


def reutilisation(state: CorpusState):
    return {"cas": w.CAS_REUTILISABLE}


def toxicite(state: CorpusState):
    return {"cas": w._analyser_cg(state["id_cg"])}


def finaliser(state: CorpusState):
    if state["mode"] == "cp":
        id_rapport = w.generate_report(state["id_cp"], cg_incertaine=state["cg_incertaine"])
        return {"resultat": w.ResultatParcours(w.STATUT_RAPPORT,
            id_version_cp=state["id_cp"], id_version_cg=state["id_cg"],
            id_rapport=id_rapport, cas_cg=state["cas"])}
    return {"resultat": w.ResultatParcours(w.STATUT_CG_ANALYSEE,
        id_version_cg=state["id_cg"], cas_cg=state["cas"])}


def build_graph():
    graph = StateGraph(CorpusState)
    for node in (ingestion, preparation_cp, recherche, classification, structuration, cache,
                 reutilisation, toxicite, finaliser):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "ingestion")
    graph.add_conditional_edges("ingestion", apres_ingestion,
        {"preparation_cp": "preparation_cp", "recherche": "recherche"})
    graph.add_conditional_edges("preparation_cp", apres_cp,
        {"fin": END, "cache": "cache"})
    graph.add_conditional_edges("recherche", apres_recherche,
        {"cache": "cache", "classification": "classification"})
    graph.add_edge("classification", "structuration")
    graph.add_edge("structuration", "cache")
    graph.add_conditional_edges("cache", apres_cache,
        {"reutilisation": "reutilisation", "toxicite": "toxicite"})
    graph.add_edge("reutilisation", "finaliser")
    graph.add_edge("toxicite", "finaliser")
    graph.add_edge("finaliser", END)
    return graph.compile()


def run_corpus(pdf_path, *, identite=None):
    return build_graph().invoke({"mode": "corpus", "pdf_path": pdf_path, "identite": identite})["resultat"]


def run_cp(pdf_path):
    return build_graph().invoke({"mode": "cp", "pdf_path": pdf_path})["resultat"]


def export_graph(path="docs/architecture/graphe_workflow.mmd"):
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(build_graph().get_graph().draw_mermaid(), encoding="utf-8")
    return destination


if __name__ == "__main__":
    print(export_graph())
