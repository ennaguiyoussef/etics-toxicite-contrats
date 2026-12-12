"""Tests avec ChromaDB réel ; Oracle simulé, embeddings réels pour la pertinence."""
import pytest
from src.rag import indexer

CLAUSES = [
    {'id_clause': 101, 'texte': "L'assureur peut mettre fin immédiatement au contrat sans notification préalable.", 'theme': 'resiliation', 'page_debut': 5, 'reference': 'Article 10'},
    {'id_clause': 102, 'texte': 'La compagnie peut rompre le contrat sans respecter de délai de préavis.', 'theme': 'resiliation', 'page_debut': 6},
    {'id_clause': 103, 'texte': 'La prime est payable annuellement par virement bancaire.', 'theme': 'obligations', 'page_debut': 7},
    {'id_clause': 104, 'texte': 'Le capital garanti est versé aux bénéficiaires en cas de décès.', 'theme': 'garanties', 'page_debut': 8},
]

@pytest.fixture
def collection(tmp_path):
    return indexer.get_collection(tmp_path / 'chroma')

@pytest.fixture
def repo(monkeypatch):
    calls = []
    def read(conn, version):
        calls.append((conn, version))
        return [dict(c, id_clause=c['id_clause'] + (version-1)*1000) for c in CLAUSES]
    monkeypatch.setattr(indexer.clause_repository, 'list_clauses', read)
    return calls

@pytest.fixture
def fake_embeddings(monkeypatch):
    monkeypatch.setattr(indexer, 'embed_clauses', lambda texts: [[1., 0.] for _ in texts])
    monkeypatch.setattr(indexer, 'embed_query', lambda query: [1., 0.])


def add(collection, version=1, conn=None):
    return indexer.index_version(conn, version, 'Assureur test', 'Vie', 'CG-001', collection)


def test_index_clauses(collection, repo, fake_embeddings):
    assert add(collection) == 4
    assert len(collection.get(include=['embeddings'])['embeddings']) == 4


def test_metadata(collection, repo, fake_embeddings):
    add(collection)
    m = collection.get(ids=['1:101'], include=['metadatas'])['metadatas'][0]
    assert {k: m[k] for k in ('id_clause','id_version','assureur','produit','reference','page')} == dict(id_clause=101,id_version=1,assureur='Assureur test',produit='Vie',reference='CG-001',page=5)


def test_no_duplicate_indexing(collection, repo, fake_embeddings, monkeypatch):
    assert add(collection) == 4
    monkeypatch.setattr(indexer, 'embed_clauses', lambda _: pytest.fail('Recalcul interdit'))
    assert add(collection) == 0
    assert collection.count() == 4


def test_new_version(collection, repo, fake_embeddings):
    assert add(collection) == 4
    assert add(collection, 2) == 4
    assert collection.count() == 8


def test_semantic_search(collection, repo):
    assert add(collection) == 4
    results = indexer.search_clauses('résiliation sans préavis', 2, collection=collection)
    assert {r['metadata']['id_clause'] for r in results} == {101, 102}
    assert len(collection.get(ids=['1:101'], include=['embeddings'])['embeddings'][0]) == 384


def test_filter(collection, repo, fake_embeddings):
    add(collection)
    add(collection, 2)
    results = indexer.search_clauses('résiliation', 10, 2, collection)
    assert len(results) == 4
    assert all(r['metadata']['id_version'] == 2 for r in results)
    assert indexer.search_clauses('résiliation', id_version=99, collection=collection) == []


def test_empty(collection):
    assert indexer.search_clauses('résiliation', collection=collection) == []


def test_repository(collection, repo, fake_embeddings):
    conn = object()
    add(collection, conn=conn)
    assert repo == [(conn, 1)]


def test_empty_version(collection, monkeypatch):
    monkeypatch.setattr(indexer.clause_repository, 'list_clauses', lambda *_: [])
    assert add(collection) == 0


def test_invalid_query(collection):
    with pytest.raises(ValueError):
        indexer.search_clauses('', collection=collection)


def test_corpus(collection, repo, fake_embeddings, monkeypatch):
    monkeypatch.setattr(indexer, 'list_versions', lambda conn, version: [dict(id_version=1, id_document=10, assureur='A', produit='P', reference='R')])
    assert indexer.index_corpus(None, collection) == 4
    assert indexer.index_corpus(None, collection) == 0
    assert collection.get(ids=['1:101'], include=['metadatas'])['metadatas'][0]['id_document'] == 10
