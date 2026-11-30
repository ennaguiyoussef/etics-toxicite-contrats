# Contrats interface

Ce que chaque module reçoit et renvoie (signatures figées au Jalon 3).

Responsable : Tous · Jalon 3 (board Trello)

## src/database — Youssef

### Règles communes
- Chaque fonction reçoit `conn` (connexion ouverte par `get_connection()`) en premier paramètre.
- Aucune fonction ne fait `commit()` : l'appelant valide ou annule tout le bloc `with`.
- INSERT → renvoie l'id créé (`int`). Lecture → `dict` / `list[dict]` (clés = colonnes du MLD), `None` si rien.
- Paramètres liés uniquement (jamais de f-string dans le SQL).
- ANALYSE_TOXICITE et EVALUER : INSERT uniquement, jamais d'UPDATE.

### assureur_repository.py
| Fonction | Renvoie | Utilisée par |
|---|---|---|
| `get_or_create_assureur(conn, nom_assureur)` | `int` id_assureur | workflow (Driss) |

### produit_repository.py
| `get_or_create_produit(conn, id_assureur, nom_produit, famille=None)` | `int` id_produit | workflow (Driss) |

### document_repository.py
| Fonction | Renvoie | Utilisée par |
|---|---|---|
| `find_version_by_hash(conn, hash_contenu)` | `dict` (id_version, id_document, type_document, reference, numero_version, id_produit) ou `None` | workflow : PDF déjà connu ? |
| `create_version(conn, id_produit, type_document, reference, numero_version, date_effet, hash_contenu)` | `int` id_version (réutilise le DOCUMENT de même produit + type + référence) | workflow |
| `find_cg(conn, id_produit, reference=None, numero_version=None)` | `list[dict]` CG candidates, la plus récente d'abord | workflow : recherche de la CG du CP |
| `link_versions(conn, id_version_source, id_version_cible, type_relation)` | `None` | workflow : CP → CG (SE_REFERE_A) |
| `get_cg_of_cp(conn, id_version_cp)` | `int` id_version de la CG ou `None` | workflow, rapport |

### section_repository.py
| `insert_section(conn, id_version, titre, niveau, ordre, page_debut, page_fin, id_section_parent=None)` | `int` id_section | workflow (après extract_structure d'Ayoub) |
| `list_sections(conn, id_version)` | `list[dict]` triées par ordre | rapport, API |

### clause_repository.py
| Fonction | Renvoie | Utilisée par |
|---|---|---|
| `insert_clause(conn, id_section, texte, theme, ordre, reference=None)` | `int` id_clause | workflow |
| `list_clauses(conn, id_version)` | `list[dict]` + titre et page_debut de la section | matching (Amina), RAG (Driss) |
| `list_clauses_sans_analyse(conn, id_version, modele, version_prompt)` | `list[dict]` clauses sans analyse avec ce modèle et ce prompt | analyze_pending (Imane) |

### garantie_repository.py
| `insert_garantie(conn, id_version, libelle, type_garantie)` | `int` id_garantie | workflow (après extract_cp) |
| `list_garanties(conn, id_version)` | `list[dict]` | matching (Amina) |

### analysis_repository.py
| Fonction | Renvoie | Utilisée par |
|---|---|---|
| `save_analyse(conn, id_clause, modele, version_prompt, evaluations)` | `int` id_analyse | analyze_pending (Imane) |
| `get_derniere_analyse(conn, id_clause)` | `dict` (score, modele, version_prompt, date_analyse, evaluations) ou `None` | scoring (Amina), API |

`evaluations` = `{"T01": ("NON", None), "T02": ("OUI", "justification"), …}` : exactement les 6 codes.
Le score est calculé par la fonction (nombre de OUI) : il ne peut pas être incohérent.
Un OUI sans justification → `ValueError`.

### rapport_repository.py
| `create_rapport(conn, id_version_cp, id_version_cg, niveau_risque, synthese, limites, selections)` | `int` id_rapport | generate_report (Driss / Amina) |
| `get_dernier_rapport(conn, id_version_cp)` | `dict` + liste des clauses sélectionnées avec statut, motif et dernière analyse, ou `None` | API GET /rapport (Amina) |

`selections` = `[(id_clause, "APPLICABLE", "motif"), …]`


## Interface LLM : `src.llm.client.LLMClient`

La fonction `ask_json(prompt: str, schema: Type[BaseModel])` est le point d'entrée unique pour interagir avec le LLM dans tout le projet.

Le fournisseur et le modèle sont configurables dans le fichier `.env`. La configuration actuellement utilisée est Mistral Large via l'API NVIDIA.

**Fonctionnement (Tâche 1) :**
1. **Entrée :** Reçoit un texte (`prompt`) et une classe Pydantic (`schema`).
2. **Exécution :** Force le LLM à formater sa réponse en JSON et injecte le schéma attendu.
3. **Validation :** Utilise Pydantic pour s'assurer que les clés et les types de données sont corrects.
4. **Tolérance aux pannes :** En cas d'erreur de formatage du LLM, la fonction effectue automatiquement une seconde tentative avant d'échouer (retourne `None`).


## Orchestration — `src/orchestration/workflow.py` - Amina


### Rôle du module

`workflow.py` enchaîne les étapes du diagramme de séquence (`architecture.html`, §2).

Il ne contient ni SQL, ni prompt, ni calcul de score : il appelle les fonctions des autres modules pour coordonner le parcours.

### Fonctions du parcours

| Signature | Renvoie | Rôle |
|---|---|---|
| `process_cp(pdf_path)` | `ResultatParcours` (`rapport` ou `cg_requise`) | Un CP → un rapport ou une demande de CG. |
| `attach_cg(id_version_cp, pdf_path, *, reference_attendue=None, version_attendue=None)` | `ResultatParcours` (`rapport`) | L'utilisateur dépose la CG demandée → rapport. |
| `process_cg(pdf_path, *, identite=None)` | `ResultatParcours` (`cg_analysee`) | Analyser une CG seule, sans CP (mode corpus). |
| `generate_report(id_version_cp, *, cg_incertaine=True)` | `int` (`id_rapport`) | Générer le rapport une fois la CG reliée au CP. |
| `choose_cg(id_version_cp, id_version_cg)` | `ResultatParcours` (`rapport`) | Générer le rapport après le choix manuel d'une CG déjà en base. |
| `find_cg_for_cp(conn, id_produit, reference=None, numero_version=None)` | `RechercheCG` | Rechercher la CG d'un CP dans Oracle (Tâche 2, interne). |

### Recherche et choix de la CG

Après extraction du CP, le workflow recherche sa CG dans Oracle. Trois cas sont possibles :

#### Cas (a) — CG trouvée et analyse réutilisable

- Le rapport est généré sans nouvel appel au LLM.
- `cas_cg = REUTILISABLE`.

#### Cas (b) — CG trouvée, mais analyse absente ou obsolète

- Les clauses sont analysées.
- Le rapport est ensuite généré.
- `cas_cg = A_REANALYSER`.

#### Cas (c) — CG introuvable ou correspondance insuffisamment fiable

- Le workflow renvoie `cg_requise`.
- La réponse contient les candidats possibles pour un choix manuel.
- La liste des candidats est vide si le produit ne possède aucune CG en base.

### Réponse `cg_requise`

La réponse contient les champs suivants :

| Champ | Description |
|---|---|
| `motif` | Raison pour laquelle le workflow ne peut pas sélectionner automatiquement la CG. |
| `candidats` | Liste des CG proposées à l'utilisateur pour un choix manuel. |
| `attendu` | Informations sur la CG annoncée par le CP : `assureur`, `produit`, `reference_cg`, `version_cg`. |

#### Valeurs possibles de `motif`

- `cg_introuvable` : le produit ne possède aucune CG en base.
- `plusieurs_candidates` : plusieurs CG correspondent et nécessitent un choix manuel.
- `aucune_correspondance_fiable` : des CG existent pour ce produit, mais aucune ne correspond suffisamment aux informations du CP.
- `cg_non_structuree` : la CG existe en base, mais ses clauses ne sont pas enregistrées. Le PDF doit être redéposé.

#### Règles complémentaires

- `deja_traite = true` si le même PDF a déjà été traité et que son rapport existe. Le workflow renvoie le rapport existant sans recommencer le traitement.
- Une CG appartenant à un autre assureur ou à un autre produit est toujours refusée.
- Un CP ne peut avoir qu'une seule CG liée. Le comportement actuel refuse l'ajout d'une autre CG si une relation existe déjà.
- Le format définitif du JSON de l'API est décidé par Driss. Il pourra reprendre les champs `statut` (`rapport` ou `cg_requise`), `cas_cg`, `motif`, `candidats`, `attendu` et `id_rapport`.

### Contrats entre modules

Les appels sont effectués sous la forme `module.fonction(...)`.

Les noms et signatures ci-dessous sont des propositions d'interface. Ils peuvent être modifiés d'un commun accord, à condition de figer les contrats avant l'intégration.

#### A. Fonctions déjà prévues dans les cartes

| Responsable | Fonction | Entrée → sortie attendue | Utilisation |
|---|---|---|---|
| Ayoub (T4) | `extractor.extract_cp(texte)` | Texte du CP → `assureur`, `produit`, `reference_cg`, `version_cg`, `garanties`, `options` (listes de libellés). | Identifier le produit et rechercher la bonne CG. |
| Ayoub (T5) | `extractor.extract_structure(texte)` | Texte de la CG → liste de sections structurées. | Enregistrer la structure de la CG en base. |
| Imane (T4) | `classifier.analyze_pending(id_version_cg)` | ID de la version CG → aucune valeur de retour attendue. | Analyser les clauses dont l'analyse est absente ou doit être actualisée. |

##### Format attendu de `extract_structure(texte)`

- Chaque section contient :
  - `titre`
  - `niveau`
  - `ordre`
  - `page_debut`
  - `page_fin`
  - `clauses`
  - `sous_sections`

- Chaque clause contient :
  - `texte`
  - `theme`
  - `ordre`
  - `reference`

#### B. Fonctions proposées pour compléter les cartes

| Responsable | Fonction proposée | Entrée → sortie attendue | Utilisation |
|---|---|---|---|
| Youssef (T6) | `ingest.ingest_pdf(pdf_path)` | Chemin du PDF → `{"texte", "hash_contenu"}`. | Extraire le texte et identifier les documents déjà connus. |
| Ayoub (T3) | `doc_type.detect_document_type(texte, type_attendu=None)` | Texte extrait du document et type attendu facultatif → `{"type_document", "confiance"}`. | Classifier le document et vérifier qu'une CG n'est pas déposée à la place d'un CP, et inversement. |
| Ayoub (T6) | `validator.validate_cp(cp, texte)` | Extraction du CP et texte original → aucune valeur si valide, sinon exception ou liste de problèmes. | Vérifier la cohérence entre extraction et PDF avant insertion en base. |
| Ayoub (T6) | `validator.validate_structure(sections, texte)` | Structure extraite et texte original → aucune valeur si valide, sinon exception ou liste de problèmes. | Empêcher l'enregistrement d'une structure incorrecte. |
| Ayoub (T6) | `privacy.remove_personal_data(texte)` | Texte du CP → texte anonymisé ou débarrassé des données personnelles. | Empêcher l'envoi de données personnelles au LLM. |
| Imane (T5) | `cache.is_cg_reusable(conn, id_version_cg)` | Connexion et ID de version CG → `bool`. | Retourner `True` si toutes les clauses disposent d'une analyse correspondant au même hash, au même modèle et à la même version du prompt. |
| Driss (T2, rapprochement) | `matching.select_clauses(conn, id_version_cp, id_version_cg)` | Connexion et IDs des versions CP et CG → `[(id_clause, statut, motif)]`. | Déterminer les clauses à inclure dans le rapport. |
| Driss (T3, score) | `scoring.build_report(conn, id_version_cp, id_version_cg, selections, ...)` | Données du CP, de la CG et sélections → `{"niveau_risque", "synthese", "limites"}`. | Construire le contenu du rapport. |

**Précision concernant T3 — `detect_document_type` :**

- La fonction reçoit le texte déjà extrait du document. L'extraction du texte des deux premières pages est effectuée en amont.
- `type_attendu` est un paramètre facultatif. Lorsqu'il est renseigné, il permet de vérifier que le type détecté correspond au type attendu.
- Les types de documents autorisés sont `CP`, `CG`, `AVENANT`, `ANNEXE` et `NOTICE`.
- La fonction renvoie le type détecté et le niveau de confiance. Une erreur est levée si la confiance est insuffisante ou si le type attendu ne correspond pas au type détecté.

#### C. Fonctions supplémentaires à valider

| Responsable | Fonction proposée | Entrée → sortie attendue | Objectif / alternative |
|---|---|---|---|
| Ayoub | `extractor.extract_cg_identity(texte)` | Texte de la CG → `assureur`, `produit`, `reference`, `numero_version`. | Vérifier l'identité de la CG. Alternative : intégrer ces champs à `extract_structure`. |
| Ayoub | `validator.validate_cg_identity(identite, texte)` | Identité attendue et texte → validation ou erreur. | Vérifier la cohérence de l'identité. Alternative : intégrer le contrôle à `validate_structure`. |
| Youssef | `document_repository.get_version(conn, id_version)` | Connexion et ID de version → dictionnaire contenant les mêmes colonnes que `find_version_by_hash`, ou `None`. | Permettre à `attach_cg` de retrouver le produit du CP à partir de son ID. Aucune alternative identifiée pour le moment. |
| Driss (T3, score) | Ajouter `cg_incertaine` à `scoring.build_report(...)`. | Paramètre booléen supplémentaire. | Permettre au module de scoring d'intégrer l'incertitude dans les limites du rapport. Alternative : le workflow ajoute lui-même cette mention aux limites renvoyées. |

### Décisions à valider

1. CP sans référence ni version, produit à une seule CG : la retenir « non confirmée » (actuel) ou demander confirmation.
2. Choix manuel : `choose_cg` parmi les `candidats` (route à décider), ou dépôt du PDF obligatoire.
3. Un CP a une seule CG : refus si une autre est déjà liée (actuel).


## Structuration des contrats — `src.structuration.schemas` (Ayoub · Tâche 2)

### Objectif

Définir les schémas Pydantic qui encadrent les données extraites par le LLM à partir des Conditions Particulières (CP) et des Conditions Générales (CG).

Les schémas constituent le contrat de sortie attendu par les fonctions d'extraction. Ils garantissent la validation des types, des champs et des valeurs autorisées.

### 1. `CPExtracted`

Représente les informations extraites des Conditions Particulières.

| Champ | Type | Description |
|---|---|---|
| `assureur` | `str` | Nom de l'assureur. |
| `produit` | `str` | Nom du produit d'assurance. |
| `reference_cg` | `str \| None` | Référence des Conditions Générales associées. |
| `version_cg` | `str \| None` | Numéro de version des Conditions Générales. |
| `garanties` | `list[str]` | Liste des libellés des garanties. |
| `options` | `list[str]` | Liste des libellés des options. |

### 2. `SectionExtracted`

Représente une section ou une sous-section extraite des Conditions Générales.

| Champ | Type | Description |
|---|---|---|
| `titre` | `str \| None` | Titre de la section. |
| `niveau` | `int` | Niveau hiérarchique (valeur par défaut : `1`). |
| `ordre` | `int` | Ordre de la section dans le document. |
| `page_debut` | `int \| None` | Première page de la section. |
| `page_fin` | `int \| None` | Dernière page de la section. |
| `sous_sections` | `list[SectionExtracted]` | Liste récursive des sous-sections. |

Les pages sont validées lorsque les deux valeurs sont renseignées : `page_fin` doit être supérieure ou égale à `page_debut`.

### 3. `ClauseExtracted`

Représente une clause extraite d'une section des Conditions Générales.

| Champ | Type | Description |
|---|---|---|
| `reference` | `str \| None` | Référence de la clause. |
| `texte` | `str` | Texte intégral de la clause. |
| `theme` | `ClauseTheme` | Thème appartenant à la liste fermée définie par `ck_clause_theme`. |
| `ordre` | `int` | Ordre de la clause dans sa section. |

Valeurs autorisées pour `theme` :

- `garanties`
- `exclusions`
- `resiliation`
- `franchise`
- `obligations`
- `indemnisation`
- `delai_de_carence`
- `autre`

### Règles communes

- Les schémas héritent de `StrictSchema`, qui interdit les champs supplémentaires (`extra="forbid"`).
- Aucun identifiant Oracle (`id_document`, `id_version`, `id_section`, `id_clause`, etc.) n'est généré par le LLM. Ces identifiants sont générés par Oracle.
- Les données personnelles ne font pas partie des champs des schémas d'extraction.
- Les garanties et les options sont représentées par des listes de libellés. Leur insertion en base utilise respectivement les types `GARANTIE` et `OPTION` de la table `GARANTIE`.

### Validation et tests

Les schémas sont définis dans `src/structuration/schemas.py`.

Les tests correspondants sont dans `tests/test_structuration.py`.

**Résultats des tests :**
- **7 tests** pour les schémas Pydantic (Tâche 2).
- **10 cas de test** pour la classification des types de documents (Tâche 3).
- **Total : 17 tests réussis** (`17 passed`).

Les tests couvrent notamment :
- La validation des données CP, sections et clauses.
- Le rejet d'un thème non autorisé.
- Le rejet d'une plage de pages invalide.
- Le rejet des champs supplémentaires.
- L'acceptation de toutes les valeurs autorisées de `ClauseTheme`.
- La classification des cinq types de documents autorisés.
- Le rejet d'une confiance insuffisante.
- Le rejet d'un type de document inattendu.
- La gestion des erreurs du LLM.
- Le rejet d'un texte vide et d'un type attendu invalide.