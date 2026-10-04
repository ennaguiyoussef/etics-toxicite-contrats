-- Remise a zero (developpement uniquement). Les erreurs "n'existe pas" sont ignorees par init_db.
DROP VIEW V_DERNIERE_ANALYSE;
DROP TABLE ANALYSES_TOXICITE PURGE;
DROP TABLE CLAUSES PURGE;
DROP TABLE CONTRATS PURGE;
