# Maquettes ETICS — Tâche 1

Quatre maquettes SVG autonomes décrivent le parcours de dépôt, d’appariement, de lecture du rapport et de consultation BI/chat. Elles sont prévues pour une revue fonctionnelle et visuelle avant évolution de l’interface.

## Fichiers

| Écran | Fichier | Contenu représenté |
|---|---|---|
| 1 — Dépôt CP | [01-depot-cp.svg](01-depot-cp.svg) | En-tête du parcours, dépôt PDF, métadonnées de démonstration, états de dépôt et action vers la recherche de CG |
| 2 — Appariement | [02-demande-cg.svg](02-demande-cg.svg) | Résumé du CP, recommandation de CG et score affiché, sélection alternative et action d’analyse |
| 3 — Rapport | [03-rapport-analyse.svg](03-rapport-analyse.svg) | Synthèse MODERE, métriques déterministes, clauses prioritaires, filtres T01–T06 et limites |
| 4 — BI & assistant | [04-dashboard-chat.svg](04-dashboard-chat.svg) | Graphiques analytiques et échange de chat avec citation indicative |

Les fichiers sont des SVG vectoriels consultables dans un navigateur ou un éditeur compatible. Leur canevas est conçu en format bureau 1440 × 1000; ils sont des supports de conception et ne remplacent pas une vérification responsive dans l’application.

## Validation fonctionnelle des contenus

- Les maquettes reprennent la palette crème et violette du frontend observé ainsi que des couleurs de statut différenciées.
- L’écran 1 précise que l’extraction actuelle est simulée à partir du nom du PDF; l’API ne lit pas réellement le contenu pour les champs affichés.
- L’écran 2 montre une recommandation de démonstration. Les alternatives de CG montrées par le frontend ne proviennent pas d’un catalogue Oracle, et la route d’association ne valide pas actuellement la compatibilité de l’identifiant choisi.
- L’écran 3 reprend les valeurs du rapport de démonstration: 10 clauses, 2 prioritaires, 20 %, niveau MODERE et score moyen 0,8. Les extraits et références ne sont pas des constats issus du PDF envoyé.
- L’écran 4 présente les séries statiques de l’API et signale le caractère illustratif de la citation. Dans l’interface actuelle, le panneau BI et le chat sont rendus avec le rapport; cette maquette représente la vue bipartite cible, pas une route/écran indépendant déjà réalisé.

## Vérifications de référence

Les routes et champs présentés ont été rapprochés de `src/api/main.py`, `src/report/scoring.py`, `frontend/src/api/client.js`, `frontend/src/App.jsx` et des composants concernés. Les contrats détaillés, formes JSON, erreurs et écarts connus se trouvent dans [Contrats d’interface](../contrats_interface.md).

À l’inspection, les chemins de documentation cités par le README racine (`docs/architecture/architecture.html`, `docs/corpus.md`, `docs/criteres_annotation.md`) n’étaient pas présents dans ce dépôt; ils n’ont donc pas servi de source de vérité. Le README racine et `frontend/README.md` décrivent un ancien état de squelette et ne reflètent pas entièrement le code présent.

