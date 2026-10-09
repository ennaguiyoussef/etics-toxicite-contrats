-- DOCUMENT, DOCUMENT_VERSION, RELATION_DOCUMENT, GARANTIE, SECTION, CLAUSE + index.
--
-- Responsable : Youssef · Tâche 3 (board Trello)

CREATE TABLE DOCUMENT (
    id_document   NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_document VARCHAR2(10)  NOT NULL,
    reference     VARCHAR2(100),
    id_produit    NUMBER NOT NULL,
    CONSTRAINT fk_document_produit FOREIGN KEY (id_produit) REFERENCES PRODUIT (id_produit),
    CONSTRAINT ck_document_type CHECK (type_document IN ('CP', 'CG', 'AVENANT', 'ANNEXE', 'NOTICE'))
);

CREATE TABLE DOCUMENT_VERSION (
    id_version     NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero_version VARCHAR2(50),
    date_effet     DATE,
    hash_contenu   VARCHAR2(64) NOT NULL,
    date_depot     TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    id_document    NUMBER NOT NULL,
    CONSTRAINT fk_version_document FOREIGN KEY (id_document) REFERENCES DOCUMENT (id_document) ON DELETE CASCADE,
    CONSTRAINT uq_version_hash UNIQUE (hash_contenu)
);

CREATE TABLE RELATION_DOCUMENT (
    id_version_source NUMBER NOT NULL,
    id_version_cible  NUMBER NOT NULL,
    type_relation     VARCHAR2(20) NOT NULL,
    CONSTRAINT pk_relation_document PRIMARY KEY (id_version_source, id_version_cible),
    CONSTRAINT fk_relation_source FOREIGN KEY (id_version_source) REFERENCES DOCUMENT_VERSION (id_version) ON DELETE CASCADE,
    CONSTRAINT fk_relation_cible  FOREIGN KEY (id_version_cible)  REFERENCES DOCUMENT_VERSION (id_version) ON DELETE CASCADE,
    CONSTRAINT ck_relation_differente CHECK (id_version_source <> id_version_cible),
    CONSTRAINT ck_relation_type CHECK (type_relation IN ('SE_REFERE_A', 'MODIFIE', 'ANNEXE_DE'))
);

CREATE TABLE GARANTIE (
    id_garantie   NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    libelle       VARCHAR2(200) NOT NULL,
    type_garantie VARCHAR2(10)  NOT NULL,
    id_version    NUMBER NOT NULL,
    CONSTRAINT fk_garantie_version FOREIGN KEY (id_version) REFERENCES DOCUMENT_VERSION (id_version) ON DELETE CASCADE,
    CONSTRAINT ck_garantie_type CHECK (type_garantie IN ('GARANTIE', 'OPTION'))
);

CREATE TABLE SECTION (
    id_section        NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    titre             VARCHAR2(300),
    niveau            NUMBER(2) DEFAULT 1 NOT NULL,
    ordre             NUMBER(5) NOT NULL,
    page_debut        NUMBER(4),
    page_fin          NUMBER(4),
    id_section_parent NUMBER,
    id_version        NUMBER NOT NULL,
    CONSTRAINT fk_section_parent  FOREIGN KEY (id_section_parent) REFERENCES SECTION (id_section),
    CONSTRAINT fk_section_version FOREIGN KEY (id_version) REFERENCES DOCUMENT_VERSION (id_version) ON DELETE CASCADE,
    CONSTRAINT ck_section_pages CHECK (page_fin IS NULL OR page_debut IS NULL OR page_fin >= page_debut)
);

CREATE TABLE CLAUSE (
    id_clause  NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference  VARCHAR2(100),
    texte      CLOB NOT NULL,
    theme      VARCHAR2(30) NOT NULL,
    ordre      NUMBER(5) NOT NULL,
    id_section NUMBER NOT NULL,
    CONSTRAINT fk_clause_section FOREIGN KEY (id_section) REFERENCES SECTION (id_section) ON DELETE CASCADE,
    CONSTRAINT ck_clause_theme CHECK (theme IN ('garanties', 'exclusions', 'resiliation', 'franchise',
                                                'obligations', 'indemnisation', 'delai_de_carence', 'autre'))
);

CREATE INDEX idx_document_produit ON DOCUMENT (id_produit);
CREATE INDEX idx_version_document ON DOCUMENT_VERSION (id_document);
CREATE INDEX idx_section_version ON SECTION (id_version);
CREATE INDEX idx_clause_section ON CLAUSE (id_section);
CREATE INDEX idx_garantie_version ON GARANTIE (id_version);
