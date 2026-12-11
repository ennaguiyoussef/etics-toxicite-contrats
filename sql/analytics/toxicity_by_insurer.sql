-- Part de clauses prioritaires par assureur et produit.
--
-- Responsable : Youssef · Tâche 7 (board Trello)
-- Règle métier : une clause est prioritaire si score_recalcule >= 2 ou sujet_sensible = 1 (OUI sur T04 ou T06).

SELECT a.id_assureur,
       a.nom_assureur,
       p.id_produit,
       p.nom_produit,
       p.famille,
       COUNT(cl.id_clause) AS nb_clauses_total,
       COUNT(v.id_clause) AS nb_clauses_analysees,
       SUM(CASE WHEN v.score_recalcule >= 2 OR v.sujet_sensible = 1 THEN 1 ELSE 0 END) AS nb_clauses_prioritaires,
       SUM(CASE WHEN v.score_recalcule = 1 AND v.sujet_sensible = 0 THEN 1 ELSE 0 END) AS nb_clauses_a_surveiller,
       SUM(CASE WHEN v.score_recalcule = 0 THEN 1 ELSE 0 END) AS nb_clauses_sans_signal,
       NVL(
           ROUND(
               100 * SUM(CASE WHEN v.score_recalcule >= 2 OR v.sujet_sensible = 1 THEN 1 ELSE 0 END)
                   / NULLIF(COUNT(v.id_clause), 0),
               2
           ),
           0
       ) AS part_prioritaires_pct,
       NVL(ROUND(AVG(v.score_recalcule), 2), 0) AS score_moyen
FROM ASSUREUR a
JOIN PRODUIT p ON p.id_assureur = a.id_assureur
JOIN DOCUMENT d ON d.id_produit = p.id_produit AND d.type_document = 'CG'
JOIN DOCUMENT_VERSION dv ON dv.id_document = d.id_document
JOIN SECTION s ON s.id_version = dv.id_version
JOIN CLAUSE cl ON cl.id_section = s.id_section
LEFT JOIN V_SCORE_CLAUSE v ON v.id_clause = cl.id_clause
GROUP BY a.id_assureur, a.nom_assureur, p.id_produit, p.nom_produit, p.famille
ORDER BY part_prioritaires_pct DESC, nb_clauses_prioritaires DESC, a.nom_assureur, p.nom_produit;
