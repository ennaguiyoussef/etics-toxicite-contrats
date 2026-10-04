SELECT ct.compagnie_assurance AS assureur,
       COUNT(*)               AS nb_clauses,
       SUM(a.toxique)         AS nb_toxiques,
       ROUND(100 * SUM(a.toxique) / COUNT(*), 1) AS pct_toxique
FROM CONTRATS ct
JOIN CLAUSES c            ON c.id_contrat = ct.id_contrat
JOIN V_DERNIERE_ANALYSE a ON a.id_clause  = c.id_clause
GROUP BY ct.compagnie_assurance
ORDER BY pct_toxique DESC
