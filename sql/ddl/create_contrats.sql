-- Table 1 : CONTRATS (une ligne par contrat). Remplie a l'Etape 2.
CREATE TABLE CONTRATS (
    id_contrat          VARCHAR2(64)  PRIMARY KEY,
    compagnie_assurance VARCHAR2(200) NOT NULL,
    type_contrat        VARCHAR2(100) NOT NULL,
    numero_police       VARCHAR2(100),
    date_effet          DATE,
    date_expiration     DATE,
    duree_contrat       NUMBER(5),      -- en mois
    montant_prime       NUMBER(12,2),
    nom_assure          VARCHAR2(200),  -- optionnel, anonymise (RGPD)
    CONSTRAINT ck_contrats_dates CHECK (date_expiration IS NULL OR date_effet IS NULL OR date_expiration >= date_effet)
);
