"""Tâche 3 : tester le vrai workflow, sans Oracle ni appels LLM.

Les interfaces encore absentes sont simulées conformément à
 docs/contrats_interface.md. La logique interne de workflow n'est pas patchée.
"""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import oracledb
from src.llm.client import LLMClient
from src.orchestration import workflow as w
from src.structuration.schemas import (
    CPExtracted, CGIdentityExtracted, SectionExtracted, ClauseExtracted,
)


@pytest.fixture
def env(monkeypatch):
    versions, links, sections, clauses, analyses = {}, {}, {}, {}, set()
    conn = object()
    active = False
    mocks = {}
    model, prompt = "modele-test", "prompt-v1"

    @contextmanager
    def connection():
        nonlocal active
        assert not active, "Connexion imbriquée"
        active = True
        try:
            yield conn
        finally:
            active = False

    def patch(module, name, effect=None, result=None, missing=False):
        mock = Mock(side_effect=effect, return_value=result)
        monkeypatch.setattr(module, name, mock, raising=not missing)
        mocks[name] = mock
        return mock

    def llm_result(value):
        def call(*args, **kwargs):
            assert not active, "Appel LLM pendant une connexion Oracle"
            return value
        return call

    def create_version(c, product, kind, hash_contenu, **kw):
        key = len(versions) + 1
        versions[key] = dict(id_version=key, id_produit=product,
                             type_document=kind, hash_contenu=hash_contenu,
                             reference=kw.get("reference"),
                             numero_version=kw.get("numero_version"))
        return key

    def find_cg(c, product, reference=None, numero_version=None):
        return [v for v in versions.values() if v['type_document'] == 'CG'
                and v['id_produit'] == product
                and (reference is None or v['reference'] == reference)
                and (numero_version is None or v['numero_version'] == numero_version)]

    def insert_section(c, version, *args, **kwargs):
        key = len(sections) + 1
        sections[key] = version
        return key

    def insert_clause(c, section, texte, theme, ordre, reference=None):
        key = sum(map(len, clauses.values())) + 1
        clauses.setdefault(sections[section], []).append(dict(
            id_clause=key, texte=texte, theme=theme, reference=reference))
        return key

    def cache_key(version, clause):
        return (versions[version]['hash_contenu'], clause['id_clause'], model, prompt)

    def reusable(c, version):
        return bool(clauses.get(version)) and all(
            cache_key(version, clause) in analyses for clause in clauses[version])

    def analyze(version):
        assert not active
        for clause in clauses[version]:
            analyses.add(cache_key(version, clause))

    def forbidden(*args, **kwargs):
        raise AssertionError("Accès réel Oracle/LLM interdit")

    monkeypatch.setattr(oracledb, "connect", forbidden)
    monkeypatch.setattr(LLMClient, "__init__", forbidden)
    monkeypatch.setattr(LLMClient, "ask_json", forbidden)
    monkeypatch.setattr(w, 'get_connection', connection)
    patch(w.ingest, 'ingest_pdf', lambda path: {'texte': str(path), 'hash_contenu': str(path)})
    patch(w.doc_type, 'detect_document_type', lambda text: llm_result(
        {'type_document': 'CP' if text == 'cp.pdf' else 'CG'})())
    patch(w.extractor, 'extract_cp', llm_result(CPExtracted(
        assureur='Assureur A', produit='Auto', reference_cg='AUTO-1',
        version_cg='2026', garanties=['Collision'])))
    patch(w.extractor, 'extract_cg_identity', lambda text: llm_result(CGIdentityExtracted(
        assureur='Assureur B' if text == 'autre.pdf' else 'Assureur A',
        produit='Auto', reference='AUTO-1', numero_version='2026'))())
    patch(w.extractor, 'extract_structure', llm_result([SectionExtracted(
        titre='Résiliation', ordre=0, page_debut=1, page_fin=1,
        clauses=[ClauseExtracted(reference='Art. 1', texte='Résiliation sans préavis',
                                 theme='resiliation', ordre=0)])]))
    for name in ('validate_cp', 'validate_cg_identity', 'validate_structure'):
        patch(w.validator, name, result=[])
    patch(w.assureur_repository, 'get_or_create_assureur',
          lambda c, name: {'Assureur A': 1, 'Assureur B': 2}[name])
    patch(w.produit_repository, 'get_or_create_produit', lambda c, insurer, name: insurer * 10)
    d = w.document_repository
    patch(d, 'find_version_by_hash', lambda c, h: next((v for v in versions.values() if v['hash_contenu'] == h), None))
    patch(d, 'create_version', create_version)
    patch(d, 'find_cg', find_cg)
    patch(d, 'get_version', lambda c, v: versions.get(v), missing=True)
    patch(d, 'get_cg_of_cp', lambda c, v: links.get(v))
    patch(d, 'link_versions', lambda c, cp, cg, relation: links.__setitem__(cp, cg))
    patch(w.garantie_repository, 'insert_garantie', result=1)
    patch(w.section_repository, 'insert_section', insert_section)
    patch(w.clause_repository, 'insert_clause', insert_clause)
    patch(w.clause_repository, 'list_clauses', lambda c, v: clauses.get(v, []))
    patch(w.cache, 'is_cg_reusable', reusable, missing=True)
    patch(w.classifier, 'analyze_pending', analyze, missing=True)
    patch(w.matching, 'select_clauses', lambda c, cp, cg: [(x['id_clause'], 'APPLICABLE', 'Clause générale') for x in clauses[cg]], missing=True)
    patch(w.scoring, 'build_report', result={'niveau_risque': 'FAIBLE', 'synthese': 'Rapport fictif', 'limites': []}, missing=True)
    patch(w.rapport_repository, 'create_rapport', result=101)
    patch(w.rapport_repository, 'get_dernier_rapport', result=None)
    return SimpleNamespace(m=mocks, versions=versions, links=links, clauses=clauses, analyses=analyses, conn=conn)


def test_cp_cg_inconnue(env):
    result = w.process_cp('cp.pdf')
    assert result.statut == 'cg_requise'
    assert result.motif == 'cg_introuvable'
    assert result.id_version_cp in env.versions
    assert result.attendu['reference_cg'] == 'AUTO-1'
    assert result.id_rapport is None
    assert not env.links
    env.m['analyze_pending'].assert_not_called()
    env.m['create_rapport'].assert_not_called()


def test_depot_cg_genere_rapport(env):
    cp = w.process_cp('cp.pdf')
    result = w.attach_cg(cp.id_version_cp, 'cg.pdf', reference_attendue='AUTO-1', version_attendue='2026')
    assert result.statut == 'rapport'
    assert result.cas_cg == 'A_REANALYSER'
    assert result.id_rapport == 101
    assert env.links[cp.id_version_cp] == result.id_version_cg
    assert env.clauses[result.id_version_cg]
    env.m['analyze_pending'].assert_called_once_with(result.id_version_cg)
    env.m['create_rapport'].assert_called_once()


def test_cg_deja_analysee_sans_llm(env):
    cp = w.process_cp('cp.pdf')
    corpus = w.process_cg('cg.pdf')
    assert corpus.cas_cg == 'A_REANALYSER'
    assert env.analyses
    for name in ('detect_document_type', 'extract_cp', 'extract_cg_identity', 'extract_structure', 'analyze_pending'):
        env.m[name].reset_mock()
        env.m[name].side_effect = AssertionError(f'Appel LLM interdit : {name}')
    result = w.attach_cg(cp.id_version_cp, 'cg.pdf', reference_attendue='AUTO-1', version_attendue='2026')
    assert result.statut == 'rapport'
    assert result.cas_cg == 'REUTILISABLE'
    assert result.id_version_cg == corpus.id_version_cg
    assert result.id_rapport == 101
    for name in ('detect_document_type', 'extract_cp', 'extract_cg_identity', 'extract_structure', 'analyze_pending'):
        env.m[name].assert_not_called()
    env.m['is_cg_reusable'].assert_called_with(env.conn, corpus.id_version_cg)


def test_cg_autre_assureur_refusee(env):
    cp = w.process_cp('cp.pdf')
    with pytest.raises(w.CGIncoherente, match='autre assureur'):
        w.attach_cg(cp.id_version_cp, 'autre.pdf', reference_attendue='AUTO-1', version_attendue='2026')
    assert len(env.versions) == 1
    assert not env.links
    env.m['insert_clause'].assert_not_called()
    env.m['analyze_pending'].assert_not_called()
    env.m['create_rapport'].assert_not_called()
