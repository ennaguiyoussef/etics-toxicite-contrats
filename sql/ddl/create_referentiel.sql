-- Tables ASSUREUR, PRODUIT, CRITERE.
--
-- Responsable : Youssef · Tâche 3 (board Trello)

CREATE TABLE ASSUREUR (
    id_assureur  NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom_assureur VARCHAR2(200) NOT NULL,
    CONSTRAINT uq_assureur_nom UNIQUE (nom_assureur)
);

CREATE TABLE PRODUIT (
    id_produit  NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom_produit VARCHAR2(200) NOT NULL,
    famille     VARCHAR2(100),
    id_assureur NUMBER NOT NULL,
    CONSTRAINT fk_produit_assureur FOREIGN KEY (id_assureur) REFERENCES ASSUREUR (id_assureur),
    CONSTRAINT uq_produit UNIQUE (id_assureur, nom_produit)
);

CREATE TABLE CRITERE (
    id_critere NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code       VARCHAR2(3)   NOT NULL,
    libelle    VARCHAR2(100) NOT NULL,
    question   VARCHAR2(400) NOT NULL,
    CONSTRAINT uq_critere_code UNIQUE (code)
);
