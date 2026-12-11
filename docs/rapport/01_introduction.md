# Chapitre 1 · Introduction et problématique « Data for Ethics »

## 1.1. Contexte et problématique

Les contrats d'assurance destinés aux particuliers — notamment dans les branches automobile, multirisque habitation et santé au Maroc — reposent sur une architecture documentaire asymétrique. Lors de la souscription, l'assuré prend principalement connaissance de ses **Conditions Particulières (CP)**, un document synthétique de quelques pages précisant son identité, le produit choisi, les plafonds, les franchises ainsi que la liste des garanties et options retenues. En revanche, l'ensemble des règles contractuelles effectives — définitions, obligations déclaratives, délais de carence, déchéances de garantie, exclusions générales et spécifiques, modalités de résiliation — figure dans les **Conditions Générales (CG)**, un document dense de 20 à 60 pages souvent mis en page sur plusieurs colonnes et rédigé dans une prose juridique technique.

Dans la pratique, l'assuré ne lit que très rarement l'intégralité des Conditions Générales avant de signer. Cette asymétrie d'information pose un enjeu direct d'éthique des données et d'équité contractuelle (*Data for Ethics*) : des clauses ambiguës, déséquilibrées, excessivement pénalisantes ou sensibles (vulnérabilité de l'assuré, usage imprécis des données personnelles, traitement différencié sans justification explicite) passent fréquemment inaperçues jusqu'à la survenance d'un sinistre.

Le projet **ETICS** (*Détection de la toxicité des contrats d'assurance*), mené dans le cadre du projet annuel DATA du Master 2 EID² (Université Sorbonne Paris Nord), répond à cette problématique : il propose d'analyser un contrat d'assurance **clause par clause** à l'aune d'une grille éthique transparente et explicable, puis de restituer à l'assuré un rapport ciblé sur **les garanties qui le concernent réellement**.

---

## 1.2. Objectifs et principes fondateurs du système

L'idée directrice d'ETICS repose sur une séparation claire entre deux rôles documentaires :

> **« La CG est une bibliothèque que l'on structure et analyse une fois pour toutes ; le CP est un guichet où chaque assuré vient obtenir un rapport ciblé sur son propre contrat. »**

À partir d'un dépôt de Conditions Particulières (CP) au format PDF, le système doit :

1. **Ingérer et dédupliquer le document** : extraire un texte propre avec repérage exact des pages (`[[PAGE n]]`) et calculer une empreinte cryptographique SHA-256 afin de reconnaître tout PDF déjà traité.
2. **Identifier les Conditions Générales associées** : rechercher automatiquement en base Oracle la version de CG correspondante (par assureur, produit, référence et numéro de version), proposer un choix manuel de repli en cas d'ambiguïté, ou inviter l'utilisateur à déposer le PDF de la CG s'il est absent.
3. **Structurer hiérarchiquement la CG sans hallucination** : découper le texte en sections, sous-sections et clauses grâce à un Grand Modèle de Langage (LLM) strictement contraint par des schémas Pydantic et vérifié par des contrôles factuels sur le texte source.
4. **Évaluer la toxicité potentielle selon six critères fermés (`T01`–`T06`)** : réutiliser les analyses déjà présentes en base lorsque la version du document (hash), le modèle et la version de prompt sont identiques ; sinon, évaluer les clauses manquantes et historiser chaque évaluation sans jamais écraser les précédentes.
5. **Produire un rapport explicable, ciblé et prudent** : rapprocher les clauses de la CG avec les garanties et options déclarées dans le CP (`APPLICABLE` ou `POTENTIELLEMENT_APPLICABLE`), calculer un score déterministe, rédiger une synthèse vulgarisée, offrir un chatbot documentaire (RAG) citant article et page, et alimenter un tableau de bord analytique multi-assureurs.

### Les six critères d'analyse (`T01` à `T06`)

Afin d'éviter les notes opaques générées arbitrairement par un LLM, l'équipe a retenu une grille fixe de six questions fermées (`OUI` / `NON`), où **la réponse `OUI` signale une difficulté potentielle** (convention unifiée garantissant la lisibilité du score) :

| Code | Critère | Question d'évaluation | Effet sur le score |
|---|---|---|---|
| **T01** | Transparence | La clause est-elle floue ou peu claire ? | +1 si `OUI` |
| **T02** | Déséquilibre / équité | La clause favorise-t-elle trop l'assureur ? | +1 si `OUI` |
| **T03** | Risque potentiellement abusif | La conséquence prévue semble-t-elle excessive ? | +1 si `OUI` |
| **T04** | Vulnérabilité / consentement | La clause peut-elle pénaliser fortement une personne vulnérable ? | +1 si `OUI` (**prioritaire d'office**) |
| **T05** | Données personnelles / vie privée | L'utilisation des données est-elle floue ou trop large ? | +1 si `OUI` |
| **T06** | Discrimination | Certaines catégories de personnes sont-elles traitées différemment sans justification ? | +1 si `OUI` (**prioritaire d'office**) |

Le score d'une clause (entier de `0` à `6`) est **calculé de manière déterministe en SQL/Python** comme la somme des réponses `OUI`. Une clause est classée **prioritaire** dès lors qu'elle obtient un score supérieur ou égal à `2`, ou qu'elle déclenche un `OUI` sur un critère sensible (`T04` ou `T06`).

---

## 1.3. Positionnement éthique et garde-fous

Un projet *Data for Ethics* portant sur le domaine juridique et assurantiel impose une rigueur méthodologique particulière :

- **Absence de qualification juridique** : ETICS n'est pas un juge ni un avocat. Les résultats ne déclarent aucune clause « illégale » ou « nulle » ; ils identifient des **clauses prioritaires** ou **à surveiller** nécessitant l'attention de l'assuré ou d'un professionnel.
- **Section « Limites » obligatoire** : chaque rapport généré comporte explicitement ses limites techniques (incertitude éventuelle sur la version de la CG rattachée, limites d'extraction ou d'anonymisation) et rappelle qu'il ne constitue pas un avis juridique.
- **Protection des données personnelles (*Privacy by Design*)** : aucune donnée nominative d'assuré n'est stockée en base Oracle. Les textes extraits sont anonymisés en amont des appels au LLM.
- **Reproductibilité et auditabilité** : la séparation stricte entre l'évaluation LLM (binaire + justification courte par critère), les contrôles factuels sur le texte PDF et le calcul du score en base relationnelle permet de tracer, comparer et auditer chaque résultat.

---

## 1.4. Organisation de l'équipe et plan du rapport

Le projet a été structuré en cinq pôles complémentaires :

- **Youssef** — *Données, ingestion & base Oracle* : configuration, modélisation MCD/MLD, DDL Oracle, jeu de données de référence (`--seed`), repositories d'accès, pipeline d'ingestion PDF, requêtes analytiques et assemblage du rapport.
- **Ayoub** — *Structuration par LLM* : client LLM partagé (`ask_json`), schémas Pydantic stricts, classification de documents, extraction CP/CG, contrôles factuels, anonymisation et évaluation de la structuration.
- **Imane** — *Détection `T01`–`T06` & évaluation* : guide d'annotation, constitution du Gold Standard, classifieur multi-critères, logique de cache et mesure des performances (précision, rappel, F1 par critère).
- **Amina** — *Orchestration & RAG* : workflow applicatif de bout en bout, recherche de CG, déclenchement LangGraph / watcher, indexation vectorielle ChromaDB, retriever et chatbot documentaire.
- **Driss** — *Rapport, API & interface* : rapprochement garanties ↔ clauses, calcul de risque et synthèse, API FastAPI et interface web React avec tableau de bord.

La suite du rapport s'articule comme suit : le **Chapitre 2** présente l'état de l'art technique et méthodologique ; le **Chapitre 3** détaille l'architecture des données, l'ingestion PDF, le modèle relationnel Oracle et les indicateurs analytiques ; les **Chapitres 4 à 7** exposent respectivement la structuration par LLM, la détection `T01`–`T06` et son évaluation, l'orchestration et le RAG, puis la génération de rapport et l'interface utilisateur ; enfin, le **Chapitre 8** dresse le bilan critique du système et ses perspectives d'évolution.
