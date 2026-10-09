-- ANALYSE_TOXICITE et EVALUER (résultat de chaque critère).
--
-- Responsable : Youssef · Tâche 3 (board Trello)
--

CREATE TABLE ANALYSE_TOXICITE (
    id_analyse     NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    score          NUMBER(1) NOT NULL,
    modele         VARCHAR2(100) NOT NULL,
    version_prompt VARCHAR2(50)  NOT NULL,
    date_analyse   TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    id_clause      NUMBER NOT NULL,
    CONSTRAINT fk_analyse_clause FOREIGN KEY (id_clause) REFERENCES CLAUSE (id_clause) ON DELETE CASCADE,
    CONSTRAINT ck_analyse_score CHECK (score BETWEEN 0 AND 6)
);

CREATE TABLE EVALUER (
    id_analyse    NUMBER NOT NULL,
    id_critere    NUMBER NOT NULL,
    resultat      VARCHAR2(3) NOT NULL,
    justification VARCHAR2(1000),
    CONSTRAINT pk_evaluer PRIMARY KEY (id_analyse, id_critere),
    CONSTRAINT fk_evaluer_analyse FOREIGN KEY (id_analyse) REFERENCES ANALYSE_TOXICITE (id_analyse) ON DELETE CASCADE,
    CONSTRAINT fk_evaluer_critere FOREIGN KEY (id_critere) REFERENCES CRITERE (id_critere),
    CONSTRAINT ck_evaluer_resultat CHECK (resultat IN ('OUI', 'NON'))
);

CREATE INDEX idx_analyse_clause ON ANALYSE_TOXICITE (id_clause);
