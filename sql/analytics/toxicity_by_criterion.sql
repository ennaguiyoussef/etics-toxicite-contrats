-- Nombre de OUI par critère T01 à T06 sur les dernières analyses.
--
-- Responsable : Youssef · Tâche 7 (board Trello)

SELECT cr.code,
       cr.libelle,
       COUNT(ev.resultat) AS nb_clauses_evaluees,
       SUM(CASE WHEN ev.resultat = 'OUI' THEN 1 ELSE 0 END) AS nb_oui,
       SUM(CASE WHEN ev.resultat = 'NON' THEN 1 ELSE 0 END) AS nb_non,
       NVL(
           ROUND(
               100 * SUM(CASE WHEN ev.resultat = 'OUI' THEN 1 ELSE 0 END)
                   / NULLIF(COUNT(ev.resultat), 0),
               2
           ),
           0
       ) AS part_oui_pct
FROM CRITERE cr
LEFT JOIN (
    SELECT e.id_critere,
           e.resultat
    FROM V_DERNIERE_ANALYSE da
    JOIN EVALUER e ON e.id_analyse = da.id_analyse
) ev ON ev.id_critere = cr.id_critere
GROUP BY cr.code, cr.libelle
ORDER BY cr.code;
