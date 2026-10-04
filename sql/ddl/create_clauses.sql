-- Table 2 : CLAUSES (1 contrat -> N clauses). Remplie a l'Etape 2.
CREATE TABLE CLAUSES (
    id_clause         VARCHAR2(80)  PRIMARY KEY,
    id_contrat        VARCHAR2(64)  NOT NULL,
    article_reference VARCHAR2(100),
    categorie         VARCHAR2(30)  NOT NULL,
    texte_original    CLOB          NOT NULL,
    CONSTRAINT fk_clauses_contrat FOREIGN KEY (id_contrat) REFERENCES CONTRATS (id_contrat) ON DELETE CASCADE,
    CONSTRAINT ck_clauses_categorie CHECK (categorie IN
        ('garanties','exclusions','resiliation','franchise','obligations','indemnisation','delai_de_carence'))
);

CREATE INDEX idx_clauses_contrat ON CLAUSES (id_contrat);
