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

La fonction `ask_json(prompt: str, schema: Type[BaseModel])` est le point d'entrée unique pour interagir avec le LLM (NVIDIA/DeepSeek) dans tout le projet.

**Fonctionnement (Tâche 1) :**
1. **Entrée :** Reçoit un texte (`prompt`) et une classe Pydantic (`schema`).
2. **Exécution :** Force le LLM à formater sa réponse en JSON et injecte le schéma attendu.
3. **Validation :** Utilise Pydantic pour s'assurer que les clés et les types de données sont corrects.
4. **Tolérance aux pannes :** En cas d'erreur de formatage du LLM, la fonction effectue automatiquement une seconde tentative avant d'échouer (retourne `None`).