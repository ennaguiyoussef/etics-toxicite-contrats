# Tâche 5 — Cache et réutilisation des analyses

**Responsable :** Imane

## Objectif

Éviter les appels LLM redondants en réutilisant les analyses de toxicité compatibles déjà enregistrées dans Oracle.

## Implémentation

Fichier : `src/toxicity/cache.py`

Fonction principale : `is_cg_reusable(conn, id_version_cg) -> bool`

Une CG est réutilisable lorsque :

- La version documentaire existe.
- Le document est de type CG.
- Le hash SHA-256 est valide.
- Toutes les clauses sont structurées et passent le contrôle initial du périmètre.
- Toutes les clauses possèdent une analyse compatible avec le modèle LLM actif et la version du prompt.

## Gestion de l'historique

En cas de changement de version documentaire, de modèle ou de prompt, les anciennes analyses ne sont pas supprimées.

Le classifier réalise uniquement les analyses manquantes pour la configuration active.

Le retour à une ancienne configuration permet de réutiliser les analyses compatibles conservées.

## Intégration avec le workflow

Le workflow appelle `is_cg_reusable()` avant de déclencher le classifier.

- True : réutilisation des analyses existantes.
- False : lancement du traitement des analyses manquantes.

## Validation

- 35 tests unitaires réussis.
- 1 test d'intégration Oracle réussi.
- Vérification du cache avant et après classification.
- Vérification du changement de modèle et de prompt.
- Conservation de l'historique.
- Absence de duplication.
- Aucun appel réel à NVIDIA pendant les tests T5.

## Limites

- Le mécanisme suppose que les versions documentaires sont immuables.
- Toute modification du prompt doit entraîner un changement de sa version.
- La sélection des analyses compatibles dans le module de rapport reste à vérifier.
- Le filtrage documentaire repose sur les contrôles initiaux du classifier.

## Exécution des tests

Tests unitaires :

`python -m pytest tests/test_cache.py -q`

Test d'intégration Oracle local :

`python -m pytest tests/test_cache_integration.py -v -s`