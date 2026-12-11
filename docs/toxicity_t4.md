# Tâche 4 — Classification de la toxicité et persistance Oracle

**Responsable :** Imane

## Objectif

Analyser les clauses des Conditions Générales selon les six critères éthiques T01 à T06 et enregistrer les résultats dans Oracle.

## Implémentation

### classify_clause(clause)

- Contrôle initial du périmètre documentaire.
- Chargement du prompt de toxicité V1.
- Appel au client LLM partagé.
- Validation du résultat avec ToxicityVerdict.
- Calcul déterministe du score de 0 à 6.
- Contrôle de la longueur des justifications.

### analyze_pending(id_version_cg)

- Vérification du type documentaire CG.
- Sélection des clauses sans analyse compatible.
- Classification des clauses.
- Insertion dans ANALYSE_TOXICITE et EVALUER.
- Conservation de l'historique des analyses.
- Transaction indépendante par clause.
- Reprise après interruption sans recalcul des analyses compatibles déjà enregistrées.

## Optimisation des appels LLM

- Une classification logique par clause pour les six critères.
- Aucun appel pour une clause déjà analysée avec le même modèle et la même version du prompt.
- Aucune tentative supplémentaire au niveau du classifier.
- Aucune connexion Oracle maintenue pendant un appel LLM.

## Validation

- 81 tests de non-régression de la Tâche 3.
- 18 tests unitaires de la Tâche 4.
- 1 test d'intégration avec Oracle réel et LLM simulé.
- Total : 100 tests réussis en 4,08 secondes.

Le test d'intégration confirme :

- L'insertion de deux analyses et douze évaluations.
- La cohérence des scores enregistrés et recalculés dans V_SCORE_CLAUSE.
- L'absence de duplication après relance.
- Le nettoyage des données fictives.

## Limites

- Le filtrage par type documentaire et titre de section ne garantit pas l'exclusion de toutes les annexes indépendantes. Une coordination avec le module de structuration reste nécessaire.
- Les tests techniques utilisent un LLM simulé. La qualité sémantique des classifications sera évaluée séparément.
- La réutilisation globale au niveau d'une CG relève de la Tâche 5.

## Exécution des tests

Tests unitaires sans Oracle ni API :

`python -m pytest tests/test_toxicity.py tests/test_classifier.py -q`

Test d'intégration sur Oracle local :

`python -m pytest tests/test_classifier_integration.py -v -s`

L'ensemble des tests de toxicité :

`python -m pytest tests/test_toxicity.py tests/test_classifier.py tests/test_classifier_integration.py -q`