"""Tâche 5 : indexation incrémentale des clauses Oracle dans ChromaDB."""
import argparse
from functools import lru_cache
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from src.database import clause_repository
from src.database.connection import fetch_all, get_connection

CHROMA_PATH = Path(__file__).resolve().parents[2] / 'data' / 'chroma'
MODEL_NAME = 'intfloat/multilingual-e5-small'
COLLECTION_NAME = 'clauses_multilingual_e5'
BATCH_SIZE = 64


@lru_cache(maxsize=1)
def get_embedding_model():
    return SentenceTransformer(MODEL_NAME)


def get_collection(path=CHROMA_PATH):
    return chromadb.PersistentClient(path=str(path)).get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=None,
        metadata={'hnsw:space': 'cosine', 'embedding_model': MODEL_NAME},
    )


def embed_clauses(texts):
    # Découpe les clauses longues, puis agrège leurs vecteurs en un seul.
    import numpy as np
    model = get_embedding_model()
    tokenizer = model.tokenizer
    limit = model.max_seq_length - tokenizer.num_special_tokens_to_add(pair=False) - len(tokenizer.encode('passage: ', add_special_tokens=False)) - 8
    passages, sizes = [], []
    for text in texts:
        tokens = tokenizer.encode(text, add_special_tokens=False)
        chunks = [tokens[i:i+limit] for i in range(0, len(tokens), limit)] or [[]]
        sizes.append(len(chunks))
        passages.extend('passage: ' + tokenizer.decode(chunk, skip_special_tokens=True) for chunk in chunks)
    vectors = model.encode(passages, batch_size=BATCH_SIZE, normalize_embeddings=True, show_progress_bar=False)
    result, offset = [], 0
    for size in sizes:
        vector = np.mean(vectors[offset:offset+size], axis=0)
        norm = np.linalg.norm(vector)
        result.append((vector / norm if norm else vector).tolist())
        offset += size
    return result


def embed_query(query):
    return get_embedding_model().encode(['query: ' + query.strip()], normalize_embeddings=True, show_progress_bar=False).tolist()[0]


def list_versions(conn, id_version=None):
    """Métadonnées des versions CG ; les textes passent exclusivement par le repository."""
    sql = '''SELECT v.id_version, d.id_document, a.nom_assureur AS assureur,
                    p.nom_produit AS produit, d.reference
             FROM DOCUMENT_VERSION v
             JOIN DOCUMENT d ON d.id_document = v.id_document
             JOIN PRODUIT p ON p.id_produit = d.id_produit
             JOIN ASSUREUR a ON a.id_assureur = p.id_assureur
             WHERE d.type_document = 'CG' '''
    params = {}
    if id_version is not None:
        sql += ' AND v.id_version = :v'
        params['v'] = int(id_version)
    with conn.cursor() as cursor:
        cursor.execute(sql + ' ORDER BY v.id_version', params)
        return fetch_all(cursor)


def index_version(conn, id_version, assureur, produit, reference, collection=None, id_document=None):
    """Ajoute uniquement les clauses absentes ; les versions sont immuables."""
    if collection is None:
        collection = get_collection()
    id_version = int(id_version)
    clauses = clause_repository.list_clauses(conn, id_version)
    records = {}
    for clause in clauses:
        cid = int(clause['id_clause'])
        text = clause['texte']
        if hasattr(text, 'read'):
            text = text.read()
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f'Clause {cid} sans texte')
        metadata = {'id_clause': cid, 'id_version': id_version,
                    'assureur': str(assureur), 'produit': str(produit),
                    'reference': str(reference or ''),
                    'reference_clause': str(clause.get('reference') or ''),
                    'theme': str(clause.get('theme') or ''),
                    'page': int(clause['page_debut']) if clause.get('page_debut') is not None else -1}
        if id_document is not None:
            metadata['id_document'] = int(id_document)
        records[f'{id_version}:{cid}'] = (text.strip(), metadata)
    ids = list(records)
    count = 0
    for start in range(0, len(ids), BATCH_SIZE):
        batch = ids[start:start+BATCH_SIZE]
        existing = set(collection.get(ids=batch, include=[])['ids'])
        new = [key for key in batch if key not in existing]
        if not new:
            continue
        texts = [records[key][0] for key in new]
        collection.add(ids=new, documents=texts, embeddings=embed_clauses(texts),
                       metadatas=[records[key][1] for key in new])
        count += len(new)
    return count


def index_corpus(conn, collection=None, id_version=None):
    if collection is None:
        collection = get_collection()
    versions = list_versions(conn, id_version)
    if id_version is not None and not versions:
        raise ValueError(f'Version CG {id_version} introuvable')
    return sum(index_version(conn, collection=collection, **version) for version in versions)


def search_clauses(query, top_k=5, id_version=None, collection=None):
    if not query or not query.strip() or top_k <= 0:
        raise ValueError('Requête vide ou top_k invalide')
    if collection is None:
        collection = get_collection()
    options = {} if id_version is None else {'where': {'id_version': int(id_version)}}
    count = len(collection.get(include=[], **options)['ids']) if options else collection.count()
    if not count:
        return []
    result = collection.query(query_embeddings=[embed_query(query)], n_results=min(top_k, count),
                              include=['documents', 'metadatas', 'distances'], **options)
    return [{'id': key, 'texte': text, 'metadata': meta, 'distance': float(distance)}
            for key, text, meta, distance in zip(result['ids'][0], result['documents'][0], result['metadatas'][0], result['distances'][0])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', type=int)
    parser.add_argument('--query')
    args = parser.parse_args()
    if args.query:
        for result in search_clauses(args.query, id_version=args.version):
            print(result)
    else:
        with get_connection() as conn:
            print(f'{index_corpus(conn, id_version=args.version)} nouvelles clauses indexées.')


if __name__ == '__main__':
    main()
