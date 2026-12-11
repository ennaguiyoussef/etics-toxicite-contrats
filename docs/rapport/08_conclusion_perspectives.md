# Chapitre 8 · Conclusion et perspectives

## 8.1. Bilan des réalisations

Le projet **ETICS** répond à un besoin concret de transparence et d'équité dans la lecture des contrats d'assurance (*Data for Ethics*). Plutôt que de confier un jugement juridique opaque à un modèle de langage, l'équipe a conçu et implémenté une chaîne complète reposant sur quatre piliers :

1. **Une architecture de données rigoureuse et reproductible** : un pipeline d'ingestion PDF capable de traiter des mises en page à deux colonnes et de tracer chaque page (`[[PAGE n]]`) ainsi qu'un modèle Oracle normalisé de **13 tables et 2 vues** (`sql/ddl/`) déployé à l'identique sous Docker, accompagné de 8 repositories testés (`tests/test_database.py`) et de 3 requêtes analytiques (`sql/analytics/`).
2. **Une structuration encadrée par des garde-fous** : validation stricte des sorties LLM par Pydantic (`extra="forbid"`), contrôles factuels vérifiant la présence effective des clauses dans le PDF source et anonymisation préalable des données personnelles.
3. **Une détection éthique explicable et cachée** : six critères fermés (`T01`–`T06`) avec justification obligatoire sur tout `OUI`, calcul déterministe du score en base et historisation non destructive permettant la réutilisation immédiate des analyses par `(hash_contenu, modele, version_prompt)`.
4. **Une restitution orientée utilisateur** : ciblage sur les garanties du CP, section « Limites » systématique, API FastAPI, interface React, tableau de bord comparatif et chatbot RAG citant la référence et la page.

### Synthèse des résultats expérimentaux

`[À compléter au Jalon 6 une fois les chapitres 4, 5, 6 et 7 finalisés :]`
- **Structuration (`scripts/evaluer_structuration.py`)** : `[...]` % de documents bien classés, `[...]` % de clauses retrouvées mot pour mot.
- **Détection `T01`–`T06` (Gold Standard)** : F1-score moyen et par critère (`[...]` sur `v2`).
- **Tests automatisés globaux** : `[...]` tests exécutés avec succès (`python -m pytest`).

---

## 8.2. Limites assumées du système

Conformément à notre démarche de transparence scientifique et éthique, plusieurs limites doivent être soulignées :

- **Absence de valeur juridique** : ETICS signale des clauses méritant une attention particulière (*clauses prioritaires* et *à surveiller*) selon une grille éthique, sans se substituer à l'interprétation d'un juriste, d'un médiateur ou d'un tribunal.
- **Périmètre MVP centré sur les PDF natifs (CP + CG)** : les documents purement scannés (images sans couche texte) sont détectés et rejetés (`ScannedPDFError`) car la reconnaissance optique de caractères (OCR) sort du périmètre MVP.
- **Anonymisation heuristique** : la détection des données personnelles (`privacy.py`) repose sur des motifs réguliers et des champs explicites ; elle réduit fortement l'exposition mais ne garantit pas le masquage exhaustif de noms ou d'adresses rédigés en prose libre.
- **Continuité inter-blocs et tableaux complexes** : le découpage des CG longues par blocs de 4 pages peut scinder certaines sections à cheval sur deux appels ou fragiliser l'extraction de barèmes tabulaires (comme les annexes d'invalidité).
- **Taille du corpus et du Gold Standard** : les seuils de risque global et les métriques d'évaluation restent tributaires de la diversité des assureurs et branches couverts dans le corpus de travail.

---

## 8.3. Perspectives d'évolution

L'architecture mise en place permet plusieurs prolongements directs sans remise en cause du socle existant :

1. **Prise en charge complète des avenants, annexes et notices** : le modèle relationnel (`DOCUMENT.type_document` et `RELATION_DOCUMENT` avec `MODIFIE` et `ANNEXE_DE`) est déjà dimensionné pour intégrer les modifications contractuelles apportées par un avenant à une CG.
2. **Intégration d'une brique OCR et d'analyse de mise en page avancée** : ajout d'un prétraitement OCR (ex. Tesseract ou modèle vision-texte) en amont de `pdf_extractor.py` pour accepter les contrats scannés et mieux préserver les tableaux.
3. **Rapprochement sémantique garanties ↔ clauses par embeddings** : exploitation de la base vectorielle ChromaDB pour affiner la distinction entre clauses `APPLICABLE` et `POTENTIELLEMENT_APPLICABLE` lorsque la terminologie diffère entre le CP et la CG.
4. **Construction d'un Data Mart analytique** : alimentation d'un schéma en étoile dédié (faits d'analyses et dimensions Assureur, Produit, Thème, Critère, Temps) pour des analyses longitudinales entre millésimes de contrats.
5. **Authentification et déploiement sécurisé** : ajout d'une gestion des comptes utilisateurs, chiffrement des dépôts et purge automatique des fichiers PDF temporaires après traitement.
