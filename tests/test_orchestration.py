"""Tests du véritable graphe avec les dépendances simulées de la tâche 3."""
from tests.test_workflow import env  # noqa: F401
from src.orchestration import workflow as w
from src.orchestration.graph import export_graph


def test_corpus_nouvelle_cg(env):
    result = w.process_cg('cg.pdf')
    assert result.statut == 'cg_analysee'
    assert result.cas_cg == 'A_REANALYSER'
    assert env.clauses[result.id_version_cg]
    env.m['detect_document_type'].assert_called_once()
    env.m['extract_structure'].assert_called_once()
    env.m['analyze_pending'].assert_called_once_with(result.id_version_cg)


def test_corpus_cache_reutilisable(env):
    first = w.process_cg('cg.pdf')
    names = ('detect_document_type', 'extract_cg_identity', 'extract_structure', 'analyze_pending')
    for name in names:
        env.m[name].reset_mock()
        env.m[name].side_effect = AssertionError('LLM interdit')
    result = w.process_cg('cg.pdf')
    assert result.cas_cg == 'REUTILISABLE'
    assert result.id_version_cg == first.id_version_cg
    for name in names:
        env.m[name].assert_not_called()


def test_corpus_cache_incompatible(env):
    first = w.process_cg('cg.pdf')
    env.analyses.clear()
    env.m['extract_structure'].reset_mock()
    env.m['analyze_pending'].reset_mock()
    result = w.process_cg('cg.pdf')
    assert result.cas_cg == 'A_REANALYSER'
    assert result.id_version_cg == first.id_version_cg
    env.m['extract_structure'].assert_not_called()
    env.m['analyze_pending'].assert_called_once_with(first.id_version_cg)


def test_cp_cg_absente(env):
    result = w.process_cp('cp.pdf')
    assert result.statut == 'cg_requise'
    env.m['analyze_pending'].assert_not_called()


def test_cp_cg_connue(env):
    corpus = w.process_cg('cg.pdf')
    env.m['analyze_pending'].reset_mock()
    result = w.process_cp('cp.pdf')
    assert result.statut == 'rapport'
    assert result.cas_cg == 'REUTILISABLE'
    assert result.id_version_cg == corpus.id_version_cg
    env.m['analyze_pending'].assert_not_called()


def test_export(tmp_path):
    path = export_graph(tmp_path / 'graph.mmd')
    assert 'classification' in path.read_text(encoding='utf-8')
    assert 'toxicite' in path.read_text(encoding='utf-8')
