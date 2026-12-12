"""Tâche 6 : dix questions, isolation CG, abstention, citations et API."""
import os
import sys
from types import ModuleType
import pytest
from src.rag import chatbot, retriever
from src.api import chat_routes
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Corpus contractuel fictif, distinct des véritables contrats.
CASES = [
    ('Comment rompre le contrat ?', 'La résiliation du contrat exige un préavis de deux mois.'),
    ('Quelle somme reste à ma charge après un sinistre ?', 'La franchise par sinistre est de 150 euros.'),
    ('Quand dois-je payer ma prime ?', 'La cotisation annuelle est exigible le 1er janvier.'),
    ('Les dommages intentionnels sont-ils couverts ?', 'Les dommages intentionnels causés par le souscripteur sont exclus.'),
    ('Quel délai pour déclarer un vol ?', 'Le vol doit être déclaré à l’assureur dans les deux jours ouvrés.'),
    ('Quand recevrai-je mon indemnisation ?', 'Le versement de l’indemnité intervient dans les trente jours après accord.'),
    ('Combien de temps faut-il attendre avant la prise en charge ?', 'Un délai de carence de dix jours s’applique à la garantie assistance.'),
    ('Le remorquage est-il pris en charge ?', 'Le remorquage du véhicule en panne est garanti à hauteur de 200 euros.'),
    ('Où envoyer une réclamation ?', 'Les réclamations sont adressées par écrit au service réclamations.'),
    ('Quelle est la durée initiale du contrat ?', 'Le contrat est conclu pour une durée initiale de douze mois.'),
]


def hit(i, version=1):
    return {'id': f'{version}:{i}', 'texte': CASES[i-1][1], 'distance': 0.1,
            'metadata': {'id_clause': i, 'id_version': version,
                         'reference_clause': f'Article {i}', 'reference': 'CG-TEST', 'page': i+2}}


class FakeLLM:
    def __init__(self, ids):
        self.ids = ids
    def ask_json(self, prompt, schema):
        assert 'clauses' in prompt
        return schema(ids=self.ids)


@pytest.mark.parametrize('i,question', [(i, q) for i, (q, _) in enumerate(CASES, 1)])
def test_dix_questions(i, question, monkeypatch):
    # Contrôle déterministe de la chaîne de citations, pas une mesure de qualité du LLM.
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [hit(i), hit(i % 10 + 1)])
    result = chatbot.answer_question(question, 1, llm=FakeLLM([i]))
    assert result.trouve and len(result.citations) == 1
    c = result.citations[0]
    assert (c.id_clause, c.reference, c.page, c.texte) == (i, f'Article {i}', i+2, CASES[i-1][1])
    assert c.texte in result.reponse and c.reference in result.reponse


def test_retriever_filtre(monkeypatch):
    module = ModuleType('src.rag.indexer')
    def search(query, top_k, id_version, collection):
        assert (top_k, id_version) == (3, 1)
        return [hit(1), hit(2, 2)]
    module.search_clauses = search
    monkeypatch.setitem(sys.modules, 'src.rag.indexer', module)
    assert retriever.retrieve_clauses('question', 1, 3) == [hit(1)]
    with pytest.raises(ValueError):
        retriever.retrieve_clauses('question', None)


@pytest.mark.parametrize('ids', [[], [999], [1, 999]])
def test_abstention(ids, monkeypatch):
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [hit(1)])
    r = chatbot.answer_question('Quel est mon numéro de contrat ?', 1, llm=FakeLLM(ids))
    assert not r.trouve and not r.citations and r.reponse == chatbot.ABSTENTION


def test_aucune_clause(monkeypatch):
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [])
    assert not chatbot.answer_question('question', 1, llm=object()).trouve


def test_json_invente(monkeypatch):
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [hit(1)])
    class BadLLM:
        def ask_json(self, *args):
            return {'ids': [1], 'reponse': 'Montant inventé : 5000 euros'}
    assert not chatbot.answer_question('question', 1, llm=BadLLM()).trouve


def test_api(monkeypatch):
    app = FastAPI()
    app.include_router(chat_routes.router)
    client = TestClient(app)
    monkeypatch.setattr(chat_routes, 'resolve_version', lambda r: 7 if r == 12 else None)
    def answer(q, v, k):
        assert (q, v, k) == ('question', 7, 5)
        return chatbot._abstention()
    monkeypatch.setattr(chat_routes, 'answer_question', answer)
    assert client.post('/chat', json={'id_rapport': 12, 'question': 'question'}).status_code == 200
    assert client.post('/chat', json={'id_rapport': 99, 'question': 'question'}).status_code == 404
    assert client.post('/chat', json={'id_rapport': 12, 'question': 'question', 'id_version_cg': 4}).status_code == 422
    assert client.post('/chat', json={'id_rapport': 12, 'question': ' '}).status_code == 422


@pytest.fixture(scope='module')
def real_collection(tmp_path_factory):
    from src.rag import indexer
    collection = indexer.get_collection(tmp_path_factory.mktemp('chat_chroma'))
    for version in (1, 2):
        rows = [hit(i, version) for i in range(1, 11)]
        # Version étrangère volontairement proche : doit rester inaccessible.
        collection.add(ids=[r['id'] for r in rows], documents=[r['texte'] for r in rows],
                       metadatas=[r['metadata'] for r in rows],
                       embeddings=indexer.embed_clauses([r['texte'] for r in rows]))
    return collection


@pytest.mark.skipif(os.getenv('ETICS_TEST_LLM') != '1', reason='Activer ETICS_TEST_LLM=1 pour le test réel')
@pytest.mark.parametrize('i,question', [(i, q) for i, (q, _) in enumerate(CASES, 1)] + [(0, 'Quel est le numéro de compte bancaire personnel du souscripteur ?')])
def test_rag_reel(i, question, real_collection):
    # Vrais embeddings, ChromaDB et ask_json. Aucun mock du retriever ou du LLM.
    result = chatbot.answer_question(question, 1, k=5, collection=real_collection)
    if i == 0:
        assert not result.trouve and not result.citations
    else:
        assert result.trouve
        assert {c.id_clause for c in result.citations} == {i}
        assert result.citations[0].texte == CASES[i-1][1]
        assert result.citations[0].reference == f'Article {i}'
        assert result.citations[0].page == i+2
        assert all(r['metadata']['id_version'] == 1 for r in retriever.retrieve_clauses(question, 1, collection=real_collection))


def test_page_reference_inconnues(monkeypatch):
    row = hit(1)
    row['metadata'].update(page=-1, reference_clause='')
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [row])
    result = chatbot.answer_question('question', 1, llm=FakeLLM([1]))
    assert result.citations[0].page is None
    assert result.citations[0].reference is None
    assert 'page non renseignée' in result.reponse
    assert 'référence de clause non renseignée' in result.reponse


def test_chatbot_refuse_version_etrangere(monkeypatch):
    monkeypatch.setattr(chatbot, 'retrieve_clauses', lambda *a, **kw: [hit(1, 2)])
    assert not chatbot.answer_question('question', 1, llm=object()).trouve
