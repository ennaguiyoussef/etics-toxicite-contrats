# Chapitre 3 · Données, ingestion et modèle relationnel

Ce chapitre présente la chaîne complète de gestion des données du projet ETICS : constitution du corpus et du jeu de référence, pipeline d'ingestion PDF, modélisation conceptuelle et logique (MCD/MLD), industrialisation Oracle sous Docker, couche d'accès par repositories et requêtes analytiques du tableau de bord.

---

## 3.1. Corpus et jeu de données de référence

### Collecte du corpus réel et règles de confidentialité

Le corpus documentaire rassemble des Conditions Générales (CG) publiques publiées sur les sites officiels d'assureurs marocains (couvrant plusieurs branches : automobile, habitation, santé) ainsi que des Conditions Particulières (CP) anonymisées. Par conformité stricte avec les règles de protection des données personnelles, aucun PDF réel ni fichier `.env` n'est versionné dans Git : les répertoires locaux `data/raw/pdf/`, `data/staging/text/`, `data/uploads/` et `data/chroma/` sont exclus via `.gitignore`, et les documents bruts sont partagés hors dépôt.

### Jeu de données de référence (`--seed`)

Pour permettre aux cinq modules (orchestration, structuration, toxicité, RAG, API/frontend) d'avancer en parallèle et de tester le pipeline sans dépendre d'appels LLM, un jeu de données réaliste a été construit dans `sql/seed/seed_samples.sql` à partir d'un document réel : la CG publique **Sanlam Maroc « Assur’Auto – Multirisque Automobile »** (42 pages, empreinte SHA-256 `f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93`), associée à un CP de test fictif (`SAN-AUTO-2026-88941`, sans aucune donnée personnelle).

Ce jeu de test chargé par `python -m src.database.init_db --reset --seed` contient :

- **1 assureur** (`Sanlam Maroc`) et **1 produit** (`Assur’Auto`, famille `auto`) ;
- **2 documents / 2 versions** (1 CG et 1 CP) reliés dans `RELATION_DOCUMENT` par `SE_REFERE_A` ;
- **8 garanties/options** sur le CP (7 de type `GARANTIE` et 1 de type `OPTION`) ;
- **17 sections hiérarchiques** sur la CG (niveaux 1 à 3 avec `page_debut` et `page_fin` calés sur les pages physiques du PDF) et **22 clauses** réelles ;
- **19 analyses de toxicité** (`modele = 'seed'`, soit `114` lignes dans `EVALUER`), laissant volontairement **3 clauses sans analyse** (`SAN-AUTO 6.3 (R8)`, `SAN-AUTO 9.3 (R11)` et `SAN-AUTO TIV-9`) afin de tester la détection des clauses en attente (`list_clauses_sans_analyse`) et les jointures externes.

---

## 3.2. Pipeline d'ingestion PDF (`src/ingestion/`)

### Contrat d'interface et séparation des responsabilités

Le module d'ingestion constitue le point d'entrée unique de tout document PDF déposé via l'API (`POST /cp`, `POST /cp/{id}/cg`) ou le mode corpus (`process_cg`). Conformément à `docs/contrats_interface.md`, sa fonction publique `ingest.ingest_pdf(pdf_path)` retourne uniquement un dictionnaire `{"texte": str, "hash_contenu": str}` et **n'effectue aucune écriture dans Oracle** : c'est l'orchestrateur (`workflow.py`) qui interroge ensuite les repositories.

L'architecture interne est découpée en quatre fichiers spécialisés :

1. **`src/ingestion/fingerprint.py` — Empreinte cryptographique (`compute_file_hash`)**  
   Calcule le condensat **SHA-256** (64 caractères hexadécimaux en minuscules) par lecture binaire par blocs de 64 Kio des **octets bruts du PDF** (et non du texte extrait). Ce choix garantit la détection immédiate d'un fichier déjà déposé via `find_version_by_hash` avant même tout coût d'extraction ou d'appel LLM, et rejette explicitement les fichiers absents (`FileNotFoundError`) ou vides (`ValueError`).

2. **`src/ingestion/pdf_extractor.py` — Extraction page par page et détection des scans (`extract_pages`)**  
   Utilise `pdfplumber` et retourne une liste ordonnée `(page.page_number, texte_brut)` :
   - **Gestion des mises en page à deux colonnes** : l'inspection du PDF réel *Sanlam Assur'Auto* montre que les pages de contenu (pages 7 à 34) sont composées en deux colonnes strictes (`mid = page.width / 2`). La fonction `_is_two_columns` analyse la répartition géométrique des mots : lorsqu'au moins 25 % des mots se trouvent dans la moitié gauche, au moins 25 % dans la moitié droite et au plus 2 % traversent la gouttière centrale, la page est découpée avec `page.crop(...)` et lue **colonne gauche complète puis colonne droite complète**. Sans cette précaution, des clauses voisines seraient entrelacées ligne à ligne.
   - **Détection des PDF scannés** : si le nombre total de caractères non blancs est inférieur à `30` (ou si la moyenne par page sur un PDF multi-pages est inférieure à `30`), `ScannedPDFError` est levée avec un message explicite (*l'OCR étant hors périmètre MVP*).

3. **`src/ingestion/text_cleaner.py` — Nettoyage fidèle et repérage des pages (`clean_pages`)**  
   Prépare le texte pour le LLM tout en préservant l'exactitude littérale des clauses (exigée par `src/structuration/validator.py`, qui vérifie chaque clause extraite par correspondance normalisée exacte ou similarité ≥ 98 %) :
   - **Marqueurs `[[PAGE n]]`** : insérés systématiquement à partir de l'index physique `page.page_number` (1 à 42), jamais d'après le numéro imprimé en bas de page (qui présente un décalage de `+1` sur Sanlam). Les marqueurs restent strictement croissants pour le découpage en blocs de 4 pages dans `extractor.py`.
   - **Suppression des lignes répétées** : `detect_repeated_lines` identifie automatiquement les lignes courtes (≤ 100 caractères) apparaissant sur au moins 25 % des pages (minimum 3 pages), ce qui élimine efficacement l'en-tête récurrent `Conditions Générales – Assur’Auto` (présent sur 19 des 42 pages de la CG Sanlam), y compris lorsqu'une phrase se poursuit de part et d'autre.
   - **Suppression des numéros de page isolés** : filtre les lignes de type `Page X / Y` ou un entier isolé proche de `page_number` (`abs(n - page_number) <= 3`), sans altérer les montants ou pourcentages dans les tableaux et clauses.
   - **Recollement des césures** : réunit les mots coupés par un tiret en fin de ligne lorsque la ligne suivante commence par une lettre minuscule (ex. `responsa-\nbilité` → `responsabilité`, `d’indem-\nnité` → `d’indemnité`), tout en conservant les tirets suivis d'une majuscule ou d'une énumération.

4. **`src/ingestion/ingest.py` — Point d'entrée (`ingest_pdf`)**  
   Enchaîne `compute_file_hash`, `extract_pages` et `clean_pages`.

### Validation du module d'ingestion

Le fichier `tests/test_ingestion.py` regroupe **8 tests automatisés** (exécutés avec succès en `7,54 s`) couvrant : le calcul et le contrôle d'erreurs du SHA-256, la détection des scans (`ScannedPDFError`), la séparation des deux colonnes, la suppression des en-têtes/numéros et le recollement des césures, ainsi qu'un **test d'intégration complet sur la vraie CG Sanlam (42 pages)** confirmant la présence des 42 marqueurs `[[PAGE 1]]` à `[[PAGE 42]]`, l'ordre dé-entrelacé des colonnes en page 10 et la validation de clauses réelles par `validator._texte_present`.

---

## 3.3. Modélisation conceptuelle (MCD) et logique (MLD)

### Modèle Conceptuel de Données (MCD)

Le schéma conceptuel a été conçu avec Mocodo (`docs/architecture/mcd/MCD.mcd`) autour du cycle de vie documentaire et analytique :

![MCD final du projet ETICS](../architecture/mcd/MCD.svg)

### Modèle Logique de Données (MLD) : 13 tables et 2 vues

Le modèle physique Oracle (`sql/ddl/`) comprend **13 tables** et **2 vues** :

| Table | Clé primaire | Clés étrangères | Rôle dans le système |
|---|---|---|---|
| `ASSUREUR` | `id_assureur` | — | Référentiel unique des compagnies d'assurance (`nom_assureur` unique). |
| `PRODUIT` | `id_produit` | `id_assureur` | Produits d'assurance rattachés à un assureur et une `famille`. |
| `CRITERE` | `id_critere` | — | Référentiel des 6 critères éthiques (`T01` à `T06`), `code` unique. |
| `DOCUMENT` | `id_document` | `id_produit` | Document logique (`type_document` ∈ `{CP, CG, AVENANT, ANNEXE, NOTICE}`, `reference`). |
| `DOCUMENT_VERSION` | `id_version` | `id_document` | Version physique d'un PDF identifiée par `hash_contenu` (SHA-256 `UNIQUE`), `numero_version`, `date_effet`, `date_depot`. |
| `RELATION_DOCUMENT` | `(id_version_source, id_version_cible)` | `id_version_source`, `id_version_cible` | Lien typé entre versions (`SE_REFERE_A` d'un CP vers sa CG, `MODIFIE`, `ANNEXE_DE`), avec `id_version_source <> id_version_cible`. |
| `GARANTIE` | `id_garantie` | `id_version` | Garanties et options déclarées dans un CP (`type_garantie` ∈ `{GARANTIE, OPTION}`). |
| `SECTION` | `id_section` | `id_version`, `id_section_parent` | Arborescence récursive des chapitres/articles d'une version avec `niveau`, `ordre`, `page_debut`, `page_fin` (`page_fin >= page_debut`). |
| `CLAUSE` | `id_clause` | `id_section` | Clauses extraites (`reference`, `texte` `CLOB`, `ordre`, `theme` contrôlé parmi 8 valeurs fermées). |
| `ANALYSE_TOXICITE` | `id_analyse` | `id_clause` | En-tête d'une évaluation de clause (`score` ∈ `0..6`, `modele`, `version_prompt`, `date_analyse`). |
| `EVALUER` | `(id_analyse, id_critere)` | `id_analyse`, `id_critere` | Verdict détaillé par critère (`resultat` ∈ `{OUI, NON}`, `justification` jusqu'à 1 000 car.). |
| `RAPPORT` | `id_rapport` | `id_version_cp`, `id_version_cg` | Rapport généré pour un couple `(CP, CG)` avec `niveau_risque` ∈ `{FAIBLE, MODERE, ELEVE}`, `synthese` et `limites` (`CLOB`). |
| `SELECTIONNER` | `(id_rapport, id_clause)` | `id_rapport`, `id_clause` | Clauses retenues dans un rapport (`statut` ∈ `{APPLICABLE, POTENTIELLEMENT_APPLICABLE}`, `motif`). |

Deux vues facilitent la lecture métier et les agrégations :

- **`V_DERNIERE_ANALYSE`** : sélectionne pour chaque `id_clause` la plus récente ligne de `ANALYSE_TOXICITE` via `ROW_NUMBER() OVER (PARTITION BY a.id_clause ORDER BY a.date_analyse DESC, a.id_analyse DESC)`.
- **`V_SCORE_CLAUSE`** : joint `V_DERNIERE_ANALYSE`, `EVALUER` et `CRITERE` afin d'exposer `score_enregistre`, `score_recalcule` (`SUM` des `OUI`) et le drapeau **`sujet_sensible`** (`1` si `T04` ou `T06` vaut `'OUI'`, `0` sinon).

### Justifications structurantes du modèle

1. **Généricité et évolutivité hors MVP** : les CP, CG, avenants, annexes et notices partagent les tables `DOCUMENT` et `DOCUMENT_VERSION`, tandis que `RELATION_DOCUMENT` (`MODIFIE`, `ANNEXE_DE`) permet d'intégrer ultérieurement les avenants sans modifier le schéma SQL.
2. **Versionnement immuable et déduplication** : `hash_contenu` est porté par `DOCUMENT_VERSION` (et non `DOCUMENT`) avec contrainte `UNIQUE`. Une nouvelle édition d'une CG crée une nouvelle version sans écraser les versions précédentes ni invalider les anciens rapports.
3. **Historisation et mécanisme de cache** : `ANALYSE_TOXICITE` et `EVALUER` sont alimentées **exclusivement par `INSERT`** (jamais par `UPDATE`). Une analyse existante est réutilisée si la version de CG (`hash_contenu`), le `modele` LLM et la `version_prompt` concordent ; tout changement crée une nouvelle analyse tout en conservant l'historique pour comparaison scientifique.
4. **Identifiants et intégrité** : toutes les clés primaires auto-incrémentées utilisent `GENERATED ALWAYS AS IDENTITY` côté Oracle (le LLM ne génère jamais d'identifiant technique).
5. **Conformité RGPD** : aucune colonne ne stocke le nom, le téléphone, l'adresse ou l'identifiant d'un assuré.

---

## 3.4. Industrialisation Oracle, repositories et requêtes analytiques

### Environnement Oracle Docker et scripts DDL

Pour garantir une base strictement identique chez les cinq membres de l'équipe, l'infrastructure s'appuie sur `docker-compose.yml` (`gvenzl/oracle-free:23-slim`, service `FREEPDB1`, utilisateur applicatif `etics` configuré via `.env`). Les scripts DDL (`sql/ddl/`) créent les 13 tables, les index sur clés étrangères (`idx_document_produit`, `idx_version_document`, `idx_section_version`, `idx_clause_section`, `idx_garantie_version`, `idx_analyse_clause`) et les 2 vues. L'outil `python -m src.database.init_db [--reset] [--seed]` automatise l'exécution ordonnée des DDL, le chargement obligatoire des 6 critères (`seed_criteres.sql`) et le chargement optionnel du jeu de test (`seed_samples.sql`).

### Couche d'accès unique (`src/database/`)

Tout dialogue avec Oracle est isolé dans `src/database/`, selon quatre règles strictes :

- **Requêtes exclusivement paramétrées** (`:nom`, jamais de f-string pour injecter des valeurs utilisateur).
- **Contrôle transactionnel centralisé** : aucune fonction de repository ne fait `commit()` ; le gestionnaire de contexte `get_connection()` valide l'ensemble du bloc ou annule (`rollback()`) en cas d'erreur.
- **Récupération atomique des identifiants** via `INSERT ... RETURNING id INTO :id`.
- **Normalisation à la lecture/écriture** (`_utlis.py` : casse, espaces, apostrophes typographiques `’` vs `'`) afin d'éviter les doublons d'assureurs ou de produits.

Les **8 repositories** couvrent l'ensemble du MLD : `assureur_repository`, `produit_repository`, `document_repository`, `section_repository`, `clause_repository`, `garantie_repository`, `analysis_repository` (qui recalcule automatiquement le `score` et interdit tout `OUI` sans justification) et `rapport_repository`. Cette couche est validée par **27 tests unitaires et d'intégration** contre Oracle dans `tests/test_database.py`.

### Requêtes analytiques du tableau de bord (`sql/analytics/`)

Les indicateurs du tableau de bord sont calculés directement en SQL sur Oracle (jamais estimés par le LLM), en appliquant la règle métier officielle d'une clause **prioritaire** (`score_recalcule >= 2 OR sujet_sensible = 1`) sur les **dernières analyses** uniquement (`V_SCORE_CLAUSE` et `V_DERNIERE_ANALYSE`) :

1. **`toxicity_by_insurer.sql`** — Part de clauses prioritaires, à surveiller et sans signal par assureur et produit (taux calculé sur le nombre de clauses analysées via `NULLIF(COUNT(v.id_clause), 0)`).
2. **`toxicity_by_criterion.sql`** — Comptage des réponses `OUI` / `NON` et taux de signalement pour chacun des 6 critères `T01`–`T06` (avec `LEFT JOIN` depuis `CRITERE` afin de conserver les 6 lignes même en l'absence de `OUI`).
3. **`toxicity_by_theme.sql`** — Répartition des clauses prioritaires et score moyen par thème contractuel (`exclusions`, `obligations`, `garanties`, `indemnisation`, `franchise`, etc.).

#### Résultats observés sur le jeu de référence `--seed` (CG Sanlam Assur’Auto)

Exécutées sur la base Oracle peuplée par `--seed` (et validées par **5 tests automatisés** dans `tests/test_analytics.py`), les trois requêtes produisent les résultats suivants :

- **Par assureur et produit** (`Sanlam Maroc` · `Assur’Auto`, famille `auto`) : `22` clauses totales, `19` analysées, **`6` clauses prioritaires (`31,58 %`)**, `5` à surveiller, `8` sans signal, score moyen `1,11`.
- **Par critère (`19` clauses évaluées)** :

| Code | Libellé | Évaluées | `OUI` | `NON` | Part de `OUI` (%) |
|---|---|---:|---:|---:|---:|
| `T01` | Transparence | 19 | 4 | 15 | 21,05 % |
| `T02` | Déséquilibre / équité | 19 | 6 | 13 | 31,58 % |
| `T03` | Risque potentiellement abusif | 19 | 6 | 13 | 31,58 % |
| `T04` | Vulnérabilité / consentement | 19 | 3 | 16 | 15,79 % |
| `T05` | Données personnelles / vie privée | 19 | 1 | 18 | 5,26 % |
| `T06` | Discrimination | 19 | 1 | 18 | 5,26 % |

- **Par thème** :

| Thème | Total | Analysées | Prioritaires | À surveiller | Sans signal | Part prioritaires (%) | Score moyen |
|---|---:|---:|---:|---:|---:|---:|---:|
| `obligations` | 5 | 4 | 3 | 1 | 0 | 75,00 % | 2,25 |
| `exclusions` | 8 | 6 | 2 | 1 | 3 | 33,33 % | 1,17 |
| `autre` | 1 | 1 | 1 | 0 | 0 | 100,00 % | 2,00 |
| `indemnisation` | 2 | 2 | 0 | 2 | 0 | 0,00 % | 1,00 |
| `garanties` | 5 | 5 | 0 | 1 | 4 | 0,00 % | 0,20 |
| `franchise` | 1 | 1 | 0 | 0 | 1 | 0,00 % | 0,00 |

*(Les résultats étendus à l'ensemble du corpus réel seront actualisés dans ce tableau après exécution complète du pipeline au Jalon 6.)*
