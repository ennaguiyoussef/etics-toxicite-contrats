# Chapitre 2 · État de l'art

La conception d'ETICS se situe au croisement de quatre domaines complémentaires : l'analyse automatisée de contrats et de clauses potentiellement déséquilibrées, l'extraction fidèle de texte depuis des documents PDF juridiques, l'usage encadré des Grands Modèles de Langage (LLM), et la protection des données personnelles dès la conception (*Privacy by Design*).

---

## 2.1. Analyse automatisée de contrats et détection de clauses abusives

L'analyse automatique de documents contractuels (conditions générales d'utilisation, baux, contrats d'assurance) constitue un axe majeur de la *LegalTech* et de l'IA éthique. Des travaux académiques de référence, tels que le projet européen **CLAUDETTE** (*Automated Detection of Unfair Clauses in Online Terms of Service*, Lippi et al., 2019), ont montré l'intérêt de décomposer l'analyse de conformité ou d'équité contractuelle en **catégories de risques prédéfinies et interprétables** plutôt qu'en un score global opaque.

Dans le secteur de l'assurance, les contrats combinent deux difficultés spécifiques par rapport aux conditions générales d'utilisation du web :

1. **Une dépendance entre deux documents distincts** : les Conditions Générales (CG) définissent le cadre exhaustif de l'assureur, mais seules les Conditions Particulières (CP) indiquent quelles garanties et options s'appliquent effectivement à un assuré donné. Évaluer la toxicité d'une CG hors contexte produit des alertes hors sujet ; à l'inverse, n'analyser que le CP masque les exclusions et déchéances cachées dans la CG.
2. **Une exigence de prudence juridique** : la qualification d'une clause comme « abusive » au sens légal relève du juge (en droit marocain, notamment au regard de la loi n° 31-08 édictant des mesures de protection du consommateur et du Code des assurances, loi n° 17-99). Les systèmes d'aide à la décision éthiques adoptent donc un **positionnement d'alerte explicable** : signaler des indices objectifs (opacité, asymétrie de délais, sanction disproportionnée, collecte floue de données) accompagnés d'une justification sourcée, sans émettre de verdict juridique définitif.

ETICS s'inscrit directement dans cette approche en associant une grille fermée de six critères (`T01`–`T06`), un ciblage par garanties souscrites et une justification systématique rattachée à l'extrait exact et à la page du contrat.

---

## 2.2. Extraction et préparation de documents PDF contractuels

Dans un pipeline de traitement documentaire, la qualité de l'extraction PDF conditionne directement la fiabilité des étapes aval : un texte tronqué, désordonné ou altéré induit des erreurs de découpage par le LLM et fait échouer les contrôles factuels.

Les contrats d'assurance publiés sous forme de PDF natifs (comme la CG *Assur'Auto* de Sanlam Maroc) présentent quatre défis récurrents :

- **Mises en page multi-colonnes** : une extraction naïve ligne par ligne concatène horizontalement la fin d'une phrase de la colonne gauche avec le début d'une phrase de la colonne droite, rendant le texte grammaticalement incohérent. Une détection géométrique de la gouttière centrale et une lecture colonne par colonne sont indispensables.
- **En-têtes, pieds de page et numérotation imprimée décalée** : les titres courants répétés à chaque page (parfois insérés au milieu d'une phrase coupée entre deux colonnes ou deux pages) brisent la continuité sémantique des clauses. De plus, la pagination imprimée sur le document diffère souvent de l'index physique du fichier PDF en raison des pages de couverture et du sommaire (décalage de `+1` constaté sur la CG Sanlam).
- **Césures typographiques et espaces insécables** : les mots coupés en fin de ligne par un tiret (`responsa-\nbilité`) empêchent la recherche exacte de termes et perturbent la tokenisation.
- **Distinction PDF natif / PDF scanné** : les PDF composés uniquement d'images ne contiennent pas de flux textuel exploitable sans reconnaissance optique de caractères (OCR). Dans un périmètre MVP, il est préférable de détecter explicitement ces documents et de les rejeter avec un message clair plutôt que d'envoyer un texte vide ou bruité aux modèles aval.

---

## 2.3. Grands Modèles de Langage (LLM) et architecture hybride

L'essor des LLM permet d'aborder l'extraction d'information non structurée et la classification sémantique en zéro-shot ou few-shot sans entraîner de modèle spécifique pour chaque assureur. Toutefois, leur utilisation directe sur des documents sensibles soulève trois limites bien documentées :

1. **Hallucinations et infidélité au texte source** : un LLM peut paraphraser, résumer ou inventer une clause qui ne figure pas mot pour mot dans le contrat.
2. **Non-déterminisme et dérive des formats** : les sorties libres en texte ou JSON peuvent varier d'un appel à l'autre, compliquant l'intégration logicielle et l'auditabilité.
3. **Coût, latence et reproductibilité** : analyser à nouveau une CG de 40 pages à chaque dépôt d'un nouveau client est prohibitif en temps de calcul et en coût d'API.

Pour lever ces verrous, l'état de l'art industriel privilégie une **architecture hybride neuro-symbolique** :

- **Sorties structurées et typées** : validation stricte des réponses JSON via des schémas **Pydantic** (`extra="forbid"`) et mécanisme de reprise contrôlée.
- **Vérification factuelle post-extraction** : contrôle automatique que les titres, références et textes de clauses produits par le LLM existent réellement dans le texte PDF extrait.
- **Séparation entre évaluation élémentaire et calcul du score** : le LLM répond uniquement par `OUI`/`NON` et une justification courte sur chaque critère ; le score agrégé et le niveau de risque sont calculés de manière déterministe en base relationnelle (SQL) et en Python.
- **Mise en cache et historisation** : identification des documents par empreinte cryptographique (`SHA-256`) et invalidation sélective uniquement en cas de changement de version du document, de modèle LLM ou de prompt.

En complément, la combinaison avec une approche **RAG** (*Retrieval-Augmented Generation*, via une base vectorielle ChromaDB alimentée par les clauses stockées en base relationnelle) permet d'offrir un assistant conversationnel ancré uniquement dans les clauses réelles du contrat, avec citation de l'article et de la page.

---

## 2.4. Protection des données personnelles (*Privacy by Design*)

Les Conditions Particulières déposées par un assuré contiennent par nature des données à caractère personnel (nom, prénom, adresse, numéro de téléphone, courriel, identifiant national type CIN/CNIE, informations d'immatriculation). Au regard des exigences du **RGPD** (Règlement européen 2016/679) et de la **loi marocaine n° 09-08** relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel, le principe de minimisation des données (*data minimization*) s'impose :

- **Minimisation en stockage** : l'évaluation de la toxicité des garanties ne requiert ni le nom de l'assuré, ni ses coordonnées. La base de données relationnelle ne stocke donc aucune table ou colonne d'identification personnelle.
- **Anonymisation en amont des appels externes** : avant tout envoi vers un fournisseur LLM distant, les données personnelles détectables sont masquées par un module dédié (`privacy.py`), tout en conservant l'assureur, le produit, les références de CG et les libellés de garanties nécessaires au diagnostic.
