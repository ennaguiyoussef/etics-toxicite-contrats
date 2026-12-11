# Rapport écrit — ETICS : Détection de la toxicité des contrats d'assurance

**Cadre académique :** Projet annuel DATA · Master 2 EID² (Exploration Informatique des Données et Décisionnel), Université Sorbonne Paris Nord  
**Thématique :** *Data for Ethics*  
**Coordination et assemblage :** Youssef (Tâche 8 · Jalon 6)

---

## 1. Sommaire et répartition des chapitres

| Fichier | Chapitre | Responsable | Tâche Trello | Statut |
|---|---|---|---|---|
| [01_introduction.md](./01_introduction.md) | 1. Introduction et problématique « Data for Ethics » | Youssef | Tâche 8 | Rédigé |
| [02_etat_de_l_art.md](./02_etat_de_l_art.md) | 2. État de l'art | Youssef | Tâche 8 | Rédigé |
| [03_donnees_et_modele.md](./03_donnees_et_modele.md) | 3. Données, ingestion et modèle relationnel | Youssef | Tâche 8 | Rédigé |
| [04_structuration_llm.md](./04_structuration_llm.md) | 4. Structuration des contrats par LLM | Ayoub | Tâche 8 | Gabarit à remplir |
| [05_detection_evaluation.md](./05_detection_evaluation.md) | 5. Détection T01–T06 et évaluation | Imane | Tâche 7 | Gabarit à remplir |
| [06_orchestration_rag.md](./06_orchestration_rag.md) | 6. Orchestration du parcours et RAG | Amina / Driss* | Tâche 8 / 7 | Gabarit à remplir |
| [07_rapport_api_interface.md](./07_rapport_api_interface.md) | 7. Génération du rapport, API et interface | Driss / Amina* | Tâche 7 / 8 | Gabarit à remplir |
| [08_conclusion_perspectives.md](./08_conclusion_perspectives.md) | 8. Conclusion et perspectives | Youssef | Tâche 8 | Trame rédigée (à finaliser au Jalon 6) |

*\*Note : la répartition entre Amina et Driss suit la version finale validée sur le board Trello (« Orchestration & RAG » vs « Rapport, API & interface »).*

---

## 2. Consignes de rédaction pour l'équipe

1. **Vocabulaire éthique et juridique** :
   - Le système est un outil d'**aide à la lecture et à la compréhension** ; il ne rend jamais de conclusion juridique.
   - Utiliser systématiquement les termes : **« clause prioritaire »** (score ≥ 2 ou critère sensible T04/T06 à OUI), **« clause à surveiller »** (score = 1 hors T04/T06), **« clause pertinente »**, **« applicable »** ou **« potentiellement applicable »**.
   - Mentionner la section obligatoire **« Limites »** et la formule : *« Ce rapport est un outil d'aide à la compréhension et ne constitue pas un avis juridique. »*
2. **Convention de notation** :
   - Pour les 6 critères `T01` à `T06`, **`OUI` signale une difficulté / un problème potentiel** sur la clause, et **`NON` indique l'absence de signal** sur ce critère.
   - Le score (de `0` à `6`) est toujours calculé de façon déterministe en SQL/Python à partir des réponses `OUI` (jamais généré directement par le LLM).
3. **Confidentialité (RGPD / Loi 09-08)** :
   - Ne jamais inclure de vraies données personnelles d'assurés (noms, numéros de téléphone, CIN, adresses, plaques, numéros de police réels) dans les captures d'écran ou les exemples de clauses/CP.
4. **Traçabilité des résultats** :
   - Appuyer chaque affirmation sur des chiffres mesurés (tests unitaires, temps, métriques sur le corpus réel ou le Gold Standard) et marquer temporairement toute métrique en attente par `[À compléter au Jalon 6]`.
   - Placer les éventuelles images ou captures dans `docs/rapport/assets/` avec des chemins relatifs (`./assets/...`).

---

## 3. Assemblage final et export PDF (Jalon 6)

Une fois tous les chapitres complétés et relus par au moins deux membres de l'équipe :

```powershell
# Concaténer les 8 chapitres dans un document unique
$chapters = Get-ChildItem docs/rapport/0*.md | Sort-Object Name
$chapters | ForEach-Object { Get-Content $_.FullName -Raw; "`n`n---`n`n" } | Set-Content docs/rapport/rapport_complet.md -Encoding UTF8

# Export PDF via Pandoc (si installé, avec moteur XeLaTeX ou WeasyPrint)
pandoc docs/rapport/rapport_complet.md -o docs/rapport/ETICS_Rapport_Final.pdf --toc --number-sections
```

*(Alternative : export PDF depuis VS Code avec l'extension Markdown PDF sur `rapport_complet.md`.)*
