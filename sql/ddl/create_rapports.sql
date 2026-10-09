-- RAPPORT et SELECTIONNER (clauses retenues + statut).
--
-- Responsable : Youssef · Tâche 3 (board Trello)
--

CREATE TABLE RAPPORT (
    id_rapport    NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_rapport  TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    niveau_risque VARCHAR2(10) NOT NULL,
    synthese      CLOB,
    limites       CLOB,
    id_version_cp NUMBER NOT NULL,
    id_version_cg NUMBER NOT NULL,
    CONSTRAINT fk_rapport_cp FOREIGN KEY (id_version_cp) REFERENCES DOCUMENT_VERSION (id_version),
    CONSTRAINT fk_rapport_cg FOREIGN KEY (id_version_cg) REFERENCES DOCUMENT_VERSION (id_version),
    CONSTRAINT ck_rapport_niveau CHECK (niveau_risque IN ('FAIBLE', 'MODERE', 'ELEVE'))
);

CREATE TABLE SELECTIONNER (
    id_rapport NUMBER NOT NULL,
    id_clause  NUMBER NOT NULL,
    statut     VARCHAR2(30) NOT NULL,
    motif      VARCHAR2(300),
    CONSTRAINT pk_selectionner PRIMARY KEY (id_rapport, id_clause),
    CONSTRAINT fk_selection_rapport FOREIGN KEY (id_rapport) REFERENCES RAPPORT (id_rapport) ON DELETE CASCADE,
    CONSTRAINT fk_selection_clause  FOREIGN KEY (id_clause)  REFERENCES CLAUSE (id_clause),
    CONSTRAINT ck_selection_statut CHECK (statut IN ('APPLICABLE', 'POTENTIELLEMENT_APPLICABLE'))
);
