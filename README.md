# ETICS : détection de la toxicité des contrats d'assurance

Pipeline : PDF → ingestion → structuration LLM → validation → **Oracle** (CONTRATS · CLAUSES · ANALYSES_TOXICITE) → analyse de toxicité → (Data Mart) → API → React.
Branches : **RAG** (CLAUSES → embeddings → ChromaDB → chatbot) et **orchestration** (LangGraph, déclenche les étapes sans transformer la donnée).

## En cours ...



