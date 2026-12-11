# Chapitre 6 · Orchestration du parcours et RAG

**Responsable :** Amina / Driss *(selon répartition Trello : Orchestration & RAG)*  
**Modules couverts :** `src/orchestration/`, `src/rag/`, `tests/test_workflow.py`, `tests/test_rag.py`

> *Gabarit à compléter : décrire l'enchaînement du workflow transactionnel, le graphe LangGraph / watcher et le pipeline RAG (ChromaDB + chatbot).*

---

## 6.1. Orchestration du parcours utilisateur (`workflow.py`)

- Points d'entrée : `process_cp(pdf_path)`, `attach_cg(...)`, `choose_cg(...)`, `process_cg(...)`, `generate_report(...)`.
- Gestion transactionnelle stricte avec Oracle : aucune connexion maintenue ouverte pendant les appels LLM lents ; écriture atomique par étape ; détection des doublons par `hash_contenu` (`deja_traite`).
- Recherche de la CG (`find_cg_for_cp`) et traitement des trois cas :
  - **(a) `REUTILISABLE`** : CG en base et analyses valides → aucun appel LLM de ré-analyse ;
  - **(b) `A_REANALYSER`** : CG en base mais analyses absentes ou obsolètes → appel à `analyze_pending` ;
  - **(c) `cg_requise`** : CG introuvable, ambiguë (`plusieurs_candidates`, `aucune_correspondance_fiable`) ou non structurée → retour des candidats ou demande de dépôt, avec refus strict d'une CG d'un autre assureur ou produit (`CGIncoherente`).

---

## 6.2. Automatisation avec LangGraph et mode corpus (`graph.py`, `watcher.py`)

- Graphe LangGraph déclenchant les étapes du parcours sans dupliquer la logique métier.
- Surveillance du dossier `data/raw/pdf/` par `watcher.py` pour alimenter automatiquement la bibliothèque de CG (`process_cg`).
- Couverture de tests avec base simulée (`tests/test_workflow.py`) : `[À compléter]`.

---

## 6.3. Indexation vectorielle et chatbot documentaire (`src/rag/`)

- **`indexer.py`** : lecture des clauses depuis Oracle (`clause_repository.list_clauses`) et indexation dans ChromaDB avec métadonnées (assureur, produit, référence d'article, `page_debut`).
- **`retriever.py`** : recherche sémantique filtrée sur la CG associée au contrat consulté.
- **`chatbot.py`** et route `POST /chat` : génération de réponses ancrées exclusivement dans les passages retrouvés, avec **citation systématique de la référence et du numéro de page**.
- `[À compléter : exemples de questions/réponses et résultats de tests tests/test_rag.py.]`
