-- Table 3 : ANALYSES_TOXICITE (1 clause -> N analyses). Alimentee a l'Etape 3 par INSERT.
-- Une re-analyse ajoute une ligne : l'historique n'est jamais ecrase.
CREATE TABLE ANALYSES_TOXICITE (
    id_analyse         NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_clause          VARCHAR2(80) NOT NULL,
    toxique            NUMBER(1)    NOT NULL,
    categorie_toxicite VARCHAR2(30),
    raison             CLOB,
    date_analyse       TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    modele             VARCHAR2(100),
    version_prompt     VARCHAR2(50),
    CONSTRAINT fk_analyses_clause FOREIGN KEY (id_clause) REFERENCES CLAUSES (id_clause) ON DELETE CASCADE,
    CONSTRAINT ck_analyses_toxique CHECK (toxique IN (0, 1)),
    CONSTRAINT ck_analyses_categorie CHECK (categorie_toxicite IS NULL OR categorie_toxicite IN
        ('manque_transparence','desequilibre_parties','clause_abusive','discrimination')),
    CONSTRAINT ck_analyses_coherence CHECK (toxique = 0 OR categorie_toxicite IS NOT NULL)
);

CREATE INDEX idx_analyses_clause ON ANALYSES_TOXICITE (id_clause);
