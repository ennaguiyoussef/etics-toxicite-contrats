SELECT a.categorie_toxicite AS categorie,
       COUNT(*)             AS nb_clauses
FROM V_DERNIERE_ANALYSE a
WHERE a.toxique = 1
GROUP BY a.categorie_toxicite
ORDER BY nb_clauses DESC
