-- Donnees FICTIVES pour debloquer tout le monde (API, dashboard, RAG, tests). Ne pas utiliser en production.
INSERT INTO CONTRATS (id_contrat, compagnie_assurance, type_contrat, numero_police, date_effet, date_expiration, duree_contrat, montant_prime)
VALUES ('CTR-001', 'Assureur Alpha', 'auto', 'POL-A-001', DATE '2025-01-01', DATE '2025-12-31', 12, 540.00);
INSERT INTO CONTRATS (id_contrat, compagnie_assurance, type_contrat, numero_police, date_effet, date_expiration, duree_contrat, montant_prime)
VALUES ('CTR-002', 'Assureur Beta', 'habitation', 'POL-B-002', DATE '2025-03-01', DATE '2026-02-28', 12, 310.50);
INSERT INTO CONTRATS (id_contrat, compagnie_assurance, type_contrat, numero_police, date_effet, date_expiration, duree_contrat, montant_prime)
VALUES ('CTR-003', 'Assureur Alpha', 'sante', 'POL-A-003', DATE '2025-06-01', DATE '2026-05-31', 12, 1200.00);

INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-001-C01', 'CTR-001', 'Art. 3.1', 'garanties', 'L''assureur garantit les dommages materiels causes au vehicule assure a la suite d''un accident de la circulation.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-001-C02', 'CTR-001', 'Art. 8.2', 'resiliation', 'L''assureur peut resilier le contrat a tout moment, sans preavis et sans avoir a justifier sa decision.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-001-C03', 'CTR-001', 'Art. 9', 'franchise', 'Une franchise de 300 euros reste a la charge de l''assure pour chaque sinistre declare.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-002-C01', 'CTR-002', 'Art. 2', 'exclusions', 'Sont exclus tous les dommages que l''assureur estimera, a sa seule appreciation, resulter d''un manque d''entretien.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-002-C02', 'CTR-002', 'Art. 5', 'indemnisation', 'L''indemnisation est versee dans un delai de 30 jours apres reception du dossier complet.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-002-C03', 'CTR-002', 'Art. 7', 'obligations', 'L''assure doit declarer tout sinistre sous 5 jours ouvres sous peine de perte totale de garantie.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-003-C01', 'CTR-003', 'Art. 4', 'delai_de_carence', 'Un delai de carence de 3 mois s''applique aux soins dentaires.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-003-C02', 'CTR-003', 'Art. 6', 'exclusions', 'Le contrat n''est pas propose aux personnes de plus de 60 ans, quel que soit leur etat de sante.');
INSERT INTO CLAUSES (id_clause, id_contrat, article_reference, categorie, texte_original)
VALUES ('CTR-003-C03', 'CTR-003', 'Art. 10', 'garanties', 'Les frais d''hospitalisation sont rembourses a hauteur de 80 pour cent du tarif conventionne.');

-- Analyses de depart (CTR-002-C03 et CTR-003-C03 restent volontairement sans analyse : file d'attente de l'Etape 3).
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-001-C01', 0, NULL, 'Clause claire et equilibree.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-001-C02', 1, 'clause_abusive', 'Resiliation unilaterale immediate sans motif ni preavis.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-001-C03', 0, NULL, 'Franchise chiffree et transparente.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-002-C01', 1, 'manque_transparence', 'Exclusion laissee a la seule appreciation de l''assureur.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-002-C02', 0, NULL, 'Delai d''indemnisation precis.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-003-C01', 0, NULL, 'Carence limitee et annoncee.', 'seed', 'v0');
INSERT INTO ANALYSES_TOXICITE (id_clause, toxique, categorie_toxicite, raison, modele, version_prompt)
VALUES ('CTR-003-C02', 1, 'discrimination', 'Exclusion fondee sur l''age, sans prise en compte de la situation individuelle.', 'seed', 'v0');
