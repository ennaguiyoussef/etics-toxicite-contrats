# Chapitre 7 · Génération du rapport, API et interface utilisateur

**Responsable :** Driss / Amina *(selon répartition Trello : Rapport, API & interface)*  
**Modules couverts :** `src/report/`, `src/api/main.py`, `frontend/`, `tests/test_report.py`

> *Gabarit à compléter : détailler la logique de rapprochement CP ↔ CG, le scoring, les endpoints FastAPI, les écrans React et les captures anonymisées.*

---

## 7.1. Rapprochement des clauses pertinentes (`matching.py`)

- Logique de sélection des clauses d'une CG au regard des garanties et options d'un CP (`APPLICABLE` vs `POTENTIELLEMENT_APPLICABLE`) et enregistrement dans la table `SELECTIONNER` avec `motif`.
- Rôle des thèmes (`exclusions`, `resiliation`, `obligations`, `franchise`, etc.) et gestion des clauses générales applicables à tout contrat.
- `[À compléter : résultats des tests et calibration éventuelle avec rapprochement sémantique.]`

---

## 7.2. Scoring déterministe, niveau de risque et section « Limites » (`scoring.py`)

- Score par clause calculé à partir des critères `OUI` (0 à 6) ; seuil de clause **prioritaire** (`score >= 2` ou `T04`/`T06` = `OUI`).
- Calcul du niveau de risque global (`FAIBLE`, `MODERE`, `ELEVE`) : seuils retenus et calibration sur le corpus / Gold Standard.
- Génération de la synthèse vulgarisée et construction de la section obligatoire **« Limites »** (mention d'incertitude CG si `cg_incertaine = True`, rappel de non-avis juridique).

---

## 7.3. API REST FastAPI (`src/api/main.py`)

- Description des endpoints exposés :
  - `POST /cp` : dépôt du CP (validation PDF uniquement) ;
  - `POST /cp/{id}/cg` : dépôt de la CG demandée (ou sélection manuelle) ;
  - `GET /rapport/{id}` : consultation du dernier rapport et des clauses sélectionnées ;
  - `GET /stats/...` : exposition des indicateurs calculés par `sql/analytics/` ;
  - `POST /chat` : interaction avec le chatbot RAG.
- Sécurité : contrôle du format PDF, CORS restreint au frontend, aucun accès direct du frontend à Oracle.

---

## 7.4. Interface web React et tableau de bord (`frontend/`)

- Parcours utilisateur complet : dépôt du CP → gestion du cas `cg_requise` → visualisation du rapport (niveau de risque, clauses prioritaires, extrait source, page, justifications).
- Tableau de bord analytique (graphiques par assureur/produit, par critère `T01`–`T06` et par thème, filtres) et panneau de chat intégré.
- `[À compléter : captures d'écran anonymisées placées dans docs/rapport/assets/.]`
