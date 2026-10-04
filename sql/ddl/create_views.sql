-- Derniere analyse de chaque clause (utilisee par le dashboard et les requetes analytiques).
CREATE OR REPLACE VIEW V_DERNIERE_ANALYSE AS
SELECT id_analyse, id_clause, toxique, categorie_toxicite, raison, date_analyse, modele, version_prompt
FROM (
    SELECT a.*,
           ROW_NUMBER() OVER (PARTITION BY a.id_clause ORDER BY a.date_analyse DESC, a.id_analyse DESC) AS rn
    FROM ANALYSES_TOXICITE a
)
WHERE rn = 1;
