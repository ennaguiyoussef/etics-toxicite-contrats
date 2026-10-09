-- Vues V_DERNIERE_ANALYSE et V_SCORE_CLAUSE.
--
-- Responsable : Youssef · Tâche 3 (board Trello)
--

CREATE OR REPLACE VIEW V_DERNIERE_ANALYSE AS
SELECT id_analyse, id_clause, score, modele, version_prompt, date_analyse
FROM (
    SELECT a.*,
           ROW_NUMBER() OVER (PARTITION BY a.id_clause
                              ORDER BY a.date_analyse DESC, a.id_analyse DESC) AS rn
    FROM ANALYSE_TOXICITE a
)
WHERE rn = 1;

CREATE OR REPLACE VIEW V_SCORE_CLAUSE AS
SELECT d.id_clause,
       d.id_analyse,
       d.score AS score_enregistre,
       SUM(CASE WHEN e.resultat = 'OUI' THEN 1 ELSE 0 END) AS score_recalcule,
       MAX(CASE WHEN c.code IN ('T04', 'T06') AND e.resultat = 'OUI' THEN 1 ELSE 0 END) AS sujet_sensible
FROM V_DERNIERE_ANALYSE d
JOIN EVALUER e ON e.id_analyse = d.id_analyse
JOIN CRITERE c ON c.id_critere = e.id_critere
GROUP BY d.id_clause, d.id_analyse, d.score;
