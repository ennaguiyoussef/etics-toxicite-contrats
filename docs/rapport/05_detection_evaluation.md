# Chapitre 5 · Détection des critères `T01`–`T06` et évaluation

**Responsable :** Imane · Tâche 7 (Trello)  
**Modules couverts :** `docs/criteres_annotation.md`, `data/gold_standard/clauses_annotees.csv`, `src/toxicity/`, `tests/test_toxicity.py`, `tests/test_cache.py`

> *Gabarit à compléter : remplacer les zones `[À compléter]` avec la méthodologie d'annotation, l'implémentation du classifieur/cache et les métriques obtenues sur le Gold Standard.*

---

## 5.1. Grille éthique `T01`–`T06` et protocole d'annotation

- Rappel de la convention (`OUI` = clause problématique / signal détecté ; `NON` = aucun signal) et critères sensibles (`T04`, `T06`).
- Règles de décision documentées dans `docs/criteres_annotation.md` (cas frontières, exemples `OUI` / `NON`).
- Constitution du Gold Standard (`data/gold_standard/clauses_annotees.csv`) : nombre de clauses annotées manuellement, provenance (assureurs/produits), répartition des classes positives par critère : `[À compléter]`.

---

## 5.2. Classifieur multi-critères et historisation (`schemas.py`, `classifier.py`)

- Structure de sortie `ToxicityVerdict` (`resultat` + `justification` obligatoire si `OUI`) et prompt versionné (`toxicity_v1.txt` → `v2`).
- Traitement incrémental via `analyze_pending(id_version_cg)` : interrogation des clauses sans analyse pour le couple `(modele, version_prompt)` courant et insertion atomique dans `ANALYSE_TOXICITE` et `EVALUER` (sans `UPDATE`).

---

## 5.3. Stratégie de cache et réutilisation (`cache.py`)

- Règle d'invalidation/réutilisation `is_cg_reusable(conn, id_version_cg)` basée sur :
  1. l'empreinte du document (`hash_contenu`),
  2. le modèle LLM actif (`modele`),
  3. la version du prompt (`version_prompt`).
- Tests de non-régression dans `tests/test_cache.py` : `[À compléter]`.

---

## 5.4. Évaluation sur le Gold Standard et itération sur les prompts (`evaluator.py`)

`[À compléter au Jalon 6 : tableau Précision, Rappel et F1-score par critère T01 à T06 pour prompt v1 puis v2, matrice/analyse des faux positifs et faux négatifs, enseignements et justification du choix final de prompt.]`

| Critère | Libellé | Support (`OUI`) | Précision | Rappel | F1-score |
|---|---|---:|---:|---:|---:|
| `T01` | Transparence | `[...]` | `[...]` | `[...]` | `[...]` |
| `T02` | Déséquilibre / équité | `[...]` | `[...]` | `[...]` | `[...]` |
| `T03` | Risque potentiellement abusif | `[...]` | `[...]` | `[...]` | `[...]` |
| `T04` | Vulnérabilité / consentement | `[...]` | `[...]` | `[...]` | `[...]` |
| `T05` | Données personnelles / vie privée | `[...]` | `[...]` | `[...]` | `[...]` |
| `T06` | Discrimination | `[...]` | `[...]` | `[...]` | `[...]` |
