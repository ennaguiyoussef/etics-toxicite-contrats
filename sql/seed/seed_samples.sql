-- Données FICTIVES pour travailler sans LLM (option --seed).
--
-- Responsable : Youssef · Tâche 4 (board Trello)
--

-- =====================================================================
-- seed_samples.sql : données de départ pour développer sans LLM
-- Source : CG Sanlam « Assur’Auto – Multirisque Automobile » (42 pages, PDF public)
--          + CP de test de l'équipe (police SAN-AUTO-2026-88941)
-- Référence : doc « ETICS · CG Sanlam Assur’Auto : extraction pour la Tâche 4 »
--
-- Contenu : 1 assureur, 1 produit, 2 documents (CG, CP), 2 versions,
--           17 sections, 22 clauses, 8 garanties, 1 lien CP -> CG,
--           19 analyses (114 lignes EVALUER), 3 clauses sans analyse.
-- Aucune donnée personnelle : rien du CP ne concerne l'assuré.
--
-- Règles d'écriture (lues par init_db.py) :
--   * une instruction se termine par un point-virgule EN FIN DE LIGNE
--   * chaque texte de clause tient sur une seule ligne
--   * les id sont générés par Oracle : on retrouve chaque parent par une
--     valeur connue (nom, référence, hash_contenu, titre)
--   * les analyses sont des données de test (modele = 'seed'), pas le Gold Standard
-- Lancer : python -m src.database.init_db --reset --seed
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Référentiel : ASSUREUR et PRODUIT
-- ---------------------------------------------------------------------
INSERT INTO ASSUREUR (nom_assureur) VALUES ('Sanlam Maroc');

INSERT INTO PRODUIT (nom_produit, famille, id_assureur)
SELECT 'Assur’Auto', 'auto', id_assureur
FROM ASSUREUR WHERE nom_assureur = 'Sanlam Maroc';

-- ---------------------------------------------------------------------
-- 2. Documents et versions (hash_contenu = vrai SHA-256 des deux PDF)
-- ---------------------------------------------------------------------
INSERT INTO DOCUMENT (type_document, reference, id_produit)
SELECT 'CG', 'Assur’Auto', p.id_produit
FROM PRODUIT p JOIN ASSUREUR a ON a.id_assureur = p.id_assureur
WHERE a.nom_assureur = 'Sanlam Maroc' AND p.nom_produit = 'Assur’Auto';

INSERT INTO DOCUMENT (type_document, reference, id_produit)
SELECT 'CP', 'SAN-AUTO-2026-88941', p.id_produit
FROM PRODUIT p JOIN ASSUREUR a ON a.id_assureur = p.id_assureur
WHERE a.nom_assureur = 'Sanlam Maroc' AND p.nom_produit = 'Assur’Auto';

-- CG : aucune version ni date imprimée dans le texte -> NULL
INSERT INTO DOCUMENT_VERSION (numero_version, date_effet, hash_contenu, id_document)
SELECT NULL, NULL, 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93', id_document
FROM DOCUMENT WHERE type_document = 'CG' AND reference = 'Assur’Auto';

INSERT INTO DOCUMENT_VERSION (numero_version, date_effet, hash_contenu, id_document)
SELECT NULL, DATE '2026-11-01', '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec', id_document
FROM DOCUMENT WHERE type_document = 'CP' AND reference = 'SAN-AUTO-2026-88941';

-- ---------------------------------------------------------------------
-- 3. Sections de la CG (parents avant enfants ; pages = numéros du fichier PDF)
-- ---------------------------------------------------------------------
-- S1
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'TITRE I · Garantie de base', 1, 1, 8, 8, NULL, id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93';

-- S1.1
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'I. Responsabilité Civile (R1)', 2, 1, 8, 8, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE I · Garantie de base';

-- S2
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'TITRE II · Garanties annexes', 1, 2, 8, 25, NULL, id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93';

-- S2.1
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'II. Protection Juridique (R2)', 2, 1, 8, 9, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE II · Garanties annexes';

-- S2.2
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'III. Protection du véhicule', 2, 2, 9, 25, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE II · Garanties annexes';

-- S2.2.5
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '5. Risque R7 : Dommages collision', 3, 5, 15, 16, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'III. Protection du véhicule';

-- S2.2.6
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '6. Risque R8 : Incendie du véhicule assuré', 3, 6, 16, 17, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'III. Protection du véhicule';

-- S2.2.7
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '7. Risque R9 : Vol du véhicule assuré', 3, 7, 17, 19, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'III. Protection du véhicule';

-- S2.2.9
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '9. Risque R11 : Bris de glaces', 3, 9, 20, 20, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'III. Protection du véhicule';

-- S2.2.18
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '18. Exclusion applicable aux risques R3 à R19', 3, 18, 25, 25, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'III. Protection du véhicule';

-- S2.3
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'IV. Protection des Occupants (R20)', 2, 3, 25, 25, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE II · Garanties annexes';

-- S3
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'TITRE III · Exclusions générales', 1, 3, 26, 27, NULL, id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93';

-- S4
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT 'TITRE IV · Fonctionnement du contrat', 1, 4, 27, 34, NULL, id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93';

-- S4.9
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '9. Primes', 2, 9, 30, 30, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE IV · Fonctionnement du contrat';

-- S4.11
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '11. Obligations de l’assuré en cas de sinistre', 2, 11, 31, 31, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE IV · Fonctionnement du contrat';

-- S4.16
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '16. Règlement des indemnités', 2, 16, 33, 34, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE IV · Fonctionnement du contrat';

-- S4.18
INSERT INTO SECTION (titre, niveau, ordre, page_debut, page_fin, id_section_parent, id_version)
SELECT '18. Subrogation', 2, 18, 34, 34, s.id_section, s.id_version
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE IV · Fonctionnement du contrat';

-- ---------------------------------------------------------------------
-- 4. Clauses (texte exact du PDF, une ligne chacune)
-- ---------------------------------------------------------------------
-- Clause 1 · page 8
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 1 (R1)',
       'La Compagnie couvre la responsabilité civile susceptible d’être engagée en raison des dommages corporels ou matériels causés à des tiers par le véhicule Assuré.',
       'garanties', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'I. Responsabilité Civile (R1)';

-- Clause 2 · page 9
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 2.3 (R2)',
       'La Compagnie dirige les opérations de défense et recours. En ce qui concerne l’exercice des recours, l’Assuré doit donner à la Compagnie les pouvoirs nécessaires et lui fournir les documents servant à fixer le montant des demandes, notamment les factures de réparation acquittées.',
       'garanties', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'II. Protection Juridique (R2)';

-- Clause 3 · page 15
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 5.1 (R7)',
       'La Compagnie garantit les dommages accidentels subis par le véhicule Assuré y compris les accessoires et les pièces de rechange dont le catalogue du constructeur prévoit la livraison en même temps que celle du véhicule, lorsque ces dommages résultent d’une collision avec : • Un véhicule terrestre à moteur, non lié à une voie ferrée, appartenant à un tiers identifié ; • Un piéton ou un cycliste identifié.',
       'garanties', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '5. Risque R7 : Dommages collision';

-- Clause 4 · page 15
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 5.1-b (R7)',
       'La collision avec un véhicule terrestre à moteur appartenant à un tiers identifié, doit faire l’objet d’un constat amiable dûment signé par les parties ou d’un procès verbal des autorités locales.',
       'obligations', 2, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '5. Risque R7 : Dommages collision';

-- Clause 5 · page 16
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 5.3 (R7)',
       'Les dommages subis par les organes du véhicule lorsque ces dommages résultent exclusivement et directement d’un défaut d’entretien ou d’usure ;',
       'exclusions', 3, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '5. Risque R7 : Dommages collision';

-- Clause 6 · page 16
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 5.4 (R7)',
       'La garantie R7 (Dommages collision) est accordée dans la limite du plafond de couverture choisi et expressément indiqué aux conditions particulières. Ce plafond constituant l’engagement maximum de la Compagnie en cas de sinistre. L’Assuré conserve à sa charge la franchise prévue par les Conditions Particulières.',
       'franchise', 4, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '5. Risque R7 : Dommages collision';

-- Clause 7 · page 17
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 6.3 (R8)',
       'Les courts circuits et incendie limités aux appareils électriques et électroniques et provenant de leur seul fonctionnement ;',
       'exclusions', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '6. Risque R8 : Incendie du véhicule assuré';

-- Clause 8 · page 17
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 7.1 (R9)',
       'De la disparition ou de la détérioration du véhicule Assuré à la suite d’un vol ou d’une tentative de vol.',
       'garanties', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '7. Risque R9 : Vol du véhicule assuré';

-- Clause 9 · page 18
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 7.3-a (R9)',
       'Les vols et tentatives de vol des véhicules non munis d’un dispositif antivol ainsi que les cas où le dispositif antivol n’a pas été endommagé à dire d’experts par suite de vol ou tentative de vol ;',
       'exclusions', 2, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '7. Risque R9 : Vol du véhicule assuré';

-- Clause 10 · page 18
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 7.3-b (R9)',
       'Les vols commis par les membres de la famille de l’Assuré habitant sous son toit ou avec leur complicité ;',
       'exclusions', 3, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '7. Risque R9 : Vol du véhicule assuré';

-- Clause 11 · page 20
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 9.1 (R11)',
       'La Compagnie garantit les dommages subis par : • Le pare-brise ; • La lunette arrière ; • Les glaces latérales ; • Les glaces des portières y compris les déflecteurs; • Le toit fixe, ouvrant ou translucide.',
       'garanties', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '9. Risque R11 : Bris de glaces';

-- Clause 12 · page 20
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 9.3 (R11)',
       'Les rayures et ébréchures n’ayant pas entrainé un bris des glaces ;',
       'exclusions', 2, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '9. Risque R11 : Bris de glaces';

-- Clause 13 · page 25
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO 18 (R3-R19)',
       'Sauf convention contraire stipulée aux Conditions Particulières, le contrat n’assure pas les dommages indirects, tels que privation de jouissance, manque à gagner et dépréciation, ainsi que les frais de dépannage et de garage consécutifs à un événement Assuré.',
       'exclusions', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '18. Exclusion applicable aux risques R3 à R19';

-- Clause 14 · page 25
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO R20-2',
       'Les conséquences directes ou indirectes, d’un état de santé défectueux notamment les attaques d’apoplexie, d’épilepsie, de paralysie, rupture d’anévrisme, syncopes, étourdissements, congestions, insolations, crampes, cécité, aliénation mentale, ivresse du conducteur, alcoolisme et toxicomanie ;',
       'exclusions', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'IV. Protection des Occupants (R20)';

-- Clause 15 · page 25
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO R20-3',
       'Il est à préciser que le capital Assuré en invalidité n’est dû que lorsque le taux d’IPP est égal à 100%.',
       'indemnisation', 2, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'IV. Protection des Occupants (R20)';

-- Clause 16 · page 27
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIII-a',
       'Sauf les cas d’incendie, de vol, violence ou utilisation du véhicule à l’insu de l’Assuré, il n’y a pas assurance lorsqu’au moment du sinistre, le conducteur du véhicule Assuré : - Est sous l’emprise de l’alcool, de stupéfiants ou d’anabolisants ;',
       'exclusions', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = 'TITRE III · Exclusions générales';

-- Clause 17 · page 30
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-9',
       'A défaut de paiement d’une prime ou d’une fraction de prime dans les dix (10) jours de son échéance et indépendamment du droit pour La Compagnie de poursuivre l’exécution du contrat en justice, celle-ci peut suspendre la garantie vingt (20) jours après la mise en demeure de l’Assuré.',
       'obligations', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '9. Primes';

-- Clause 18 · page 31
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-11-a',
       'Sous peine de déchéance, l’Assuré doit, sauf cas fortuit ou de force majeure, déclarer à La Compagnie dès qu’il en a eu connaissance et au plus tard dans les cinq (5) jours de sa survenance, tout sinistre de nature à entraîner la garantie de ce dernier.',
       'obligations', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '11. Obligations de l’assuré en cas de sinistre';

-- Clause 19 · page 31
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-11-b',
       'Déclarer à son assureur, le vol du véhicule Assuré au plus tard dans les 24 heures (week-end et jours fériés non compris) ;',
       'obligations', 2, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '11. Obligations de l’assuré en cas de sinistre';

-- Clause 20 · page 31
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-11-c',
       'Se soumettre aux contrôles des médecins mandatés par la compagnie sous peine de perdre tout droit à indemnité.',
       'obligations', 3, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '11. Obligations de l’assuré en cas de sinistre';

-- Clause 21 · page 34
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-16',
       'En ce qui concerne le risque vol , le règlement ne peut être exigé par l’Assuré qu’après un délai de trente jours à dater de la déclaration du sinistre.',
       'indemnisation', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '16. Règlement des indemnités';

-- Clause 22 · page 34
INSERT INTO CLAUSE (reference, texte, theme, ordre, id_section)
SELECT 'SAN-AUTO TIV-18',
       'La Compagnie peut être déchargée, en tout ou en partie de sa garantie envers l’Assuré, quand la subrogation ne peut plus, par le fait de l’Assuré, s’opérer en faveur de La Compagnie.',
       'autre', 1, s.id_section
FROM SECTION s JOIN DOCUMENT_VERSION v ON v.id_version = s.id_version
WHERE v.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93' AND s.titre = '18. Subrogation';

-- ---------------------------------------------------------------------
-- 5. Garanties et options déclarées dans le CP
-- ---------------------------------------------------------------------
INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Responsabilité Civile (Obligatoire)', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Défense et Recours', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Incendie du Véhicule', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Vol & Tentative de Vol', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Bris de Glaces (Pare-brise, vitres, lunette)', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Dommages Collision', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Sécurité Conducteur & Passagers', 'GARANTIE', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

INSERT INTO GARANTIE (libelle, type_garantie, id_version)
SELECT 'Assistance Sanlam 24h/24 & 7j/7 (N° 3434)', 'OPTION', id_version
FROM DOCUMENT_VERSION WHERE hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec';

-- ---------------------------------------------------------------------
-- 6. Lien CP -> CG (résultat du « choix manuel » : le CP ne cite pas ses CG)
-- ---------------------------------------------------------------------
INSERT INTO RELATION_DOCUMENT (id_version_source, id_version_cible, type_relation)
SELECT cp.id_version, cg.id_version, 'SE_REFERE_A'
FROM DOCUMENT_VERSION cp CROSS JOIN DOCUMENT_VERSION cg
WHERE cp.hash_contenu = '6328816f28a0e745741ccd9d805da65bc9bb522a6c78824de8b001d3dc6a93ec'
  AND cg.hash_contenu = 'f83221fa674b72d1c30d1ac782a11ffab804f5337e180286254d62f5e51b0a93';

-- ---------------------------------------------------------------------
-- 7. Analyses T01 à T06 (score = nombre de OUI) puis 6 lignes EVALUER chacune
--    Clauses volontairement SANS analyse : SAN-AUTO 6.3 (R8), SAN-AUTO 9.3 (R11), SAN-AUTO TIV-9
-- ---------------------------------------------------------------------
-- Clause 1 · SAN-AUTO 1 (R1) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 1 (R1)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 1 (R1)' AND a.modele = 'seed';

-- Clause 2 · SAN-AUTO 2.3 (R2) · score 1 · OUI : T02
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 1, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 2.3 (R2)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T02') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T02' THEN 'L’assureur pilote seul la défense ; l’assuré doit lui céder ses pouvoirs.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 2.3 (R2)' AND a.modele = 'seed';

-- Clause 3 · SAN-AUTO 5.1 (R7) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 5.1 (R7)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 5.1 (R7)' AND a.modele = 'seed';

-- Clause 4 · SAN-AUTO 5.1-b (R7) · score 1 · OUI : T03
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 1, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 5.1-b (R7)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T03') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T03' THEN 'Sans constat signé ou PV, la collision n’est pas couverte, même si elle est réelle.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 5.1-b (R7)' AND a.modele = 'seed';

-- Clause 5 · SAN-AUTO 5.3 (R7) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 5.3 (R7)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 5.3 (R7)' AND a.modele = 'seed';

-- Clause 6 · SAN-AUTO 5.4 (R7) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 5.4 (R7)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 5.4 (R7)' AND a.modele = 'seed';

-- Clause 8 · SAN-AUTO 7.1 (R9) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 7.1 (R9)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 7.1 (R9)' AND a.modele = 'seed';

-- Clause 9 · SAN-AUTO 7.3-a (R9) · score 3 · OUI : T01, T02, T03
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 3, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 7.3-a (R9)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T01', 'T02', 'T03') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T01' THEN 'Le type d’antivol exigé n’est pas défini.' WHEN 'T02' THEN 'L’appréciation est laissée aux experts choisis par l’assureur.' WHEN 'T03' THEN 'Un vol réel peut être refusé si l’antivol est intact.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 7.3-a (R9)' AND a.modele = 'seed';

-- Clause 10 · SAN-AUTO 7.3-b (R9) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 7.3-b (R9)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 7.3-b (R9)' AND a.modele = 'seed';

-- Clause 11 · SAN-AUTO 9.1 (R11) · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 9.1 (R11)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 9.1 (R11)' AND a.modele = 'seed';

-- Clause 13 · SAN-AUTO 18 (R3-R19) · score 1 · OUI : T03
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 1, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO 18 (R3-R19)';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T03') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T03' THEN 'Les frais de dépannage d’un sinistre garanti restent à la charge de l’assuré.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO 18 (R3-R19)' AND a.modele = 'seed';

-- Clause 14 · SAN-AUTO R20-2 · score 3 · OUI : T01, T04, T06
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 3, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO R20-2';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T01', 'T04', 'T06') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T01' THEN '« Directes ou indirectes » : périmètre très large.' WHEN 'T04' THEN 'Pénalise fortement les personnes malades ou handicapées.' WHEN 'T06' THEN 'Traite à part des pathologies (cécité, épilepsie) sans lien prouvé avec l’accident.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO R20-2' AND a.modele = 'seed';

-- Clause 15 · SAN-AUTO R20-3 · score 1 · OUI : T01
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 1, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO R20-3';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T01') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T01' THEN 'Le mot « capital » cache que seule l’invalidité totale le déclenche.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO R20-3' AND a.modele = 'seed';

-- Clause 16 · SAN-AUTO TIII-a · score 0
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 0, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIII-a';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       'NON',
       NULL
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIII-a' AND a.modele = 'seed';

-- Clause 18 · SAN-AUTO TIV-11-a · score 3 · OUI : T02, T03, T04
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 3, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIV-11-a';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T02', 'T03', 'T04') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T02' THEN 'L’assuré a 5 jours ; aucun délai équivalent n’engage l’assureur.' WHEN 'T03' THEN 'Un retard entraîne la perte totale du droit (déchéance).' WHEN 'T04' THEN 'Délai court pour une personne hospitalisée ou peu à l’aise avec les démarches.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIV-11-a' AND a.modele = 'seed';

-- Clause 19 · SAN-AUTO TIV-11-b · score 2 · OUI : T02, T04
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 2, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIV-11-b';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T02', 'T04') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T02' THEN '24 h pour l’assuré, contre 30 jours avant tout paiement par l’assureur (16).' WHEN 'T04' THEN 'Délai très court, difficile à tenir pour une personne vulnérable.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIV-11-b' AND a.modele = 'seed';

-- Clause 20 · SAN-AUTO TIV-11-c · score 3 · OUI : T02, T03, T05
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 3, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIV-11-c';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T02', 'T03', 'T05') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T02' THEN 'Médecins choisis par l’assureur seul.' WHEN 'T03' THEN 'Perte de « tout droit » : sanction totale.' WHEN 'T05' THEN 'Accès à des données médicales sans limite d’usage précisée.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIV-11-c' AND a.modele = 'seed';

-- Clause 21 · SAN-AUTO TIV-16 · score 1 · OUI : T02
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 1, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIV-16';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T02') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T02' THEN 'Asymétrie avec le délai de 24 h imposé à l’assuré.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIV-16' AND a.modele = 'seed';

-- Clause 22 · SAN-AUTO TIV-18 · score 2 · OUI : T01, T03
INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause)
SELECT 2, 'seed', 'v0', id_clause FROM CLAUSE WHERE reference = 'SAN-AUTO TIV-18';

INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification)
SELECT a.id_analyse, c.id_critere,
       CASE WHEN c.code IN ('T01', 'T03') THEN 'OUI' ELSE 'NON' END,
       CASE c.code WHEN 'T01' THEN '« Par le fait de l’Assuré » n’est pas défini.' WHEN 'T03' THEN 'Peut aller jusqu’à la perte totale de la garantie.' END
FROM ANALYSE_TOXICITE a
JOIN CLAUSE cl ON cl.id_clause = a.id_clause
CROSS JOIN CRITERE c
WHERE cl.reference = 'SAN-AUTO TIV-18' AND a.modele = 'seed';

INSERT INTO ASSUREUR (nom_assureur) VALUES ('Atlas Assurances');

INSERT INTO PRODUIT (nom_produit, famille, id_assureur)
SELECT 'Atlas Auto', 'auto', id_assureur
FROM ASSUREUR WHERE nom_assureur = 'Atlas Assurances';

INSERT INTO PRODUIT (nom_produit, famille, id_assureur)
SELECT 'Atlas Habitation', 'habitation', id_assureur
FROM ASSUREUR WHERE nom_assureur = 'Atlas Assurances';

INSERT INTO DOCUMENT (type_document, reference, id_produit)
SELECT 'CG', 'ATLAS-AUTO-CG', p.id_produit
FROM PRODUIT p JOIN ASSUREUR a ON a.id_assureur = p.id_assureur
WHERE a.nom_assureur = 'Atlas Assurances' AND p.nom_produit = 'Atlas Auto';

INSERT INTO DOCUMENT_VERSION (numero_version, date_effet, hash_contenu, id_document)
SELECT '2025', DATE '2025-01-01', 'HASH_2025', id_document
FROM DOCUMENT WHERE type_document = 'CG' AND reference = 'ATLAS-AUTO-CG';

INSERT INTO DOCUMENT_VERSION (numero_version, date_effet, hash_contenu, id_document)
SELECT '2026', DATE '2026-01-01', 'HASH_2026', id_document
FROM DOCUMENT WHERE type_document = 'CG' AND reference = 'ATLAS-AUTO-CG';
