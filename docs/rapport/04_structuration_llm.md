# Chapitre 4 · Structuration des contrats par LLM

**Responsable :** Ayoub · Tâche 8 (Trello)  
**Modules couverts :** `src/llm/client.py`, `src/structuration/`, `scripts/evaluer_structuration.py`, `tests/test_llm.py`, `tests/test_structuration.py`

> *Gabarit à compléter : remplacer les zones `[À compléter]` avec tes explications, extraits d'architecture et mesures réelles.*

---

## 4.1. Client LLM partagé et contrats de sortie (`src/llm/client.py`, `schemas.py`)

- Choix du fournisseur et du modèle LLM (Mistral Large via l'API NVIDIA, configuration `.env`).
- Interface unique `ask_json(prompt, schema)` avec validation Pydantic et tolérance aux pannes (seconde tentative avant retour `None`).
- Schémas stricts héritant de `StrictSchema` (`extra="forbid"`) :
  - `CPExtracted` (`assureur`, `produit`, `reference_cg`, `version_cg`, `garanties`, `options`),
  - `CGIdentityExtracted`,
  - `SectionExtracted` (structure récursive et contrôle `page_fin >= page_debut`),
  - `ClauseExtracted` (liste fermée des 8 thèmes `ClauseTheme`).
- Résultat du test de robustesse sur 10 appels consécutifs (`tests/test_llm.py`) : `[À compléter]`.

---

## 4.2. Classification du document et extraction du CP (`doc_type.py`, `extractor.py`)

- Classification sur les deux premières pages parmi `{CP, CG, AVENANT, ANNEXE, NOTICE}` avec seuil de confiance `0.75`.
- Extraction des Conditions Particulières (`extract_cp`) via le prompt versionné `extraction_cp_v1.txt`.
- `[À compléter : exemples de résultats et gestion des cas limites (CP sans référence ni version)]`.

---

## 4.3. Structuration hiérarchique des Conditions Générales (`extract_structure`)

- Découpage du texte nettoyé en blocs de 4 pages (`PAGES_PAR_CHUNK = 4`) à l'aide des marqueurs `[[PAGE n]]`.
- Passage du bloc précédent comme contexte non extractible pour préserver la continuité des sections.
- Stratégie retenue (et limites actuelles) pour la fusion éventuelle de sections scindées entre deux blocs : `[À compléter]`.

---

## 4.4. Contrôles factuels et protection des données personnelles (`validator.py`, `privacy.py`)

- Contrôles factuels (`validate_cp`, `validate_cg_identity`, `validate_structure`) : vérification de la présence des titres, références et clauses dans le texte source (correspondance normalisée ou similarité ≥ `0.98`), et cohérence des numéros `[[PAGE n]]`.
- Anonymisation préalable (`remove_personal_data`) par motifs réguliers et remplacement par `[DONNEE_PERSONNELLE_MASQUEE]` avant chaque appel LLM.
- Limites assumées de l'anonymisation par expressions régulières : `[À compléter]`.

---

## 4.5. Évaluation chiffrée sur le corpus réel (`scripts/evaluer_structuration.py`)

`[À compléter au Jalon 6 avec le tableau de résultats de la Tâche 7 : % de documents bien classés, % de champs CP corrects, % de clauses retrouvées mot pour mot, taux de rejet par les contrôles factuels, et analyse des échecs typiques (tableaux, clauses sur 2 pages, etc.).]`
