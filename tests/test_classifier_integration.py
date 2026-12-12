
"""Test d'intégration T4 : Oracle réel, LLM simulé."""

import hashlib
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.database.connection import get_connection
from src.database import (
    assureur_repository,
    produit_repository,
    document_repository,
    section_repository,
    clause_repository,
)
from src.toxicity import classifier as c
from src.toxicity.schemas import ToxicityVerdict


def make_verdict(positive_codes):
    return ToxicityVerdict.model_validate({
        f"T0{i}": {
            "resultat": (
                "oui" if f"T0{i}" in positive_codes else "non"
            ),
            "justification": (
                "Justification fictive pour le test Oracle."
                if f"T0{i}" in positive_codes else ""
            ),
        }
        for i in range(1, 7)
    })


# ==================================================
# 1. Création d'une CG fictive dans Oracle
# ==================================================

@pytest.fixture
def cg_test():

    # Identifiant unique pour isoler les données de test.
    suffixe = uuid4().hex[:12]

    hash_contenu = hashlib.sha256(
        suffixe.encode("utf-8")
    ).hexdigest()

    with get_connection() as conn:

        id_assureur = (
            assureur_repository.get_or_create_assureur(
                conn,
                f"ETICS TEST T4 {suffixe}",
            )
        )

        id_produit = (
            produit_repository.get_or_create_produit(
                conn,
                id_assureur,
                "Assurance Auto Test",
            )
        )

        id_version = document_repository.create_version(
            conn,
            id_produit=id_produit,
            type_document="CG",
            hash_contenu=hash_contenu,
            reference=f"TEST-T4-{suffixe}",
            numero_version="1",
        )

        id_section = section_repository.insert_section(
            conn,
            id_version=id_version,
            titre="Obligations de l'assuré",
            niveau=1,
            ordre=0,
            page_debut=1,
            page_fin=1,
        )

        id_clause_1 = clause_repository.insert_clause(
            conn,
            id_section=id_section,
            texte=(
                "Tout retard de déclaration entraîne "
                "la perte totale des garanties."
            ),
            theme="obligations",
            ordre=0,
            reference="Article 1",
        )

        id_clause_2 = clause_repository.insert_clause(
            conn,
            id_section=id_section,
            texte=(
                "L'assuré dispose de cinq jours ouvrés "
                "pour déclarer le sinistre."
            ),
            theme="obligations",
            ordre=1,
            reference="Article 2",
        )

    try:
        yield id_version, id_clause_1, id_clause_2

    finally:

        # Nettoyage limité aux données fictives du test.

        with get_connection() as conn:
            cur = conn.cursor()

            cur.execute("""
                DELETE FROM EVALUER
                WHERE id_analyse IN (
                    SELECT id_analyse
                    FROM ANALYSE_TOXICITE
                    WHERE id_clause IN (:c1, :c2)
                )
            """, c1=id_clause_1, c2=id_clause_2)

            cur.execute("""
                DELETE FROM ANALYSE_TOXICITE
                WHERE id_clause IN (:c1, :c2)
            """, c1=id_clause_1, c2=id_clause_2)

            cur.execute("""
                DELETE FROM CLAUSE
                WHERE id_clause IN (:c1, :c2)
            """, c1=id_clause_1, c2=id_clause_2)

            cur.execute("""
                DELETE FROM SECTION
                WHERE id_section = :s
            """, s=id_section)

            cur.execute("""
                SELECT id_document
                FROM DOCUMENT_VERSION
                WHERE id_version = :v
            """, v=id_version)

            id_document = cur.fetchone()[0]

            cur.execute("""
                DELETE FROM DOCUMENT_VERSION
                WHERE id_version = :v
            """, v=id_version)

            cur.execute("""
                DELETE FROM DOCUMENT
                WHERE id_document = :d
            """, d=id_document)

            cur.execute("""
                DELETE FROM PRODUIT
                WHERE id_produit = :p
            """, p=id_produit)

            cur.execute("""
                DELETE FROM ASSUREUR
                WHERE id_assureur = :a
            """, a=id_assureur)

        print("\n[OK] Donnees fictives nettoyees.")


# ==================================================
# 2. Test d'intégration du classifier
# ==================================================

def test_analyze_pending_oracle(cg_test, monkeypatch):

    id_version, id_clause_1, id_clause_2 = cg_test

    modele = "etics-test-t4"

    # Simulation du LLM : aucun appel NVIDIA.

    fake_llm = SimpleNamespace(
        model=modele,
        ask_json=Mock(side_effect=[
            make_verdict(["T01", "T03"]),
            make_verdict([]),
        ]),
    )

    factory = Mock(return_value=fake_llm)

    monkeypatch.setattr(
        c,
        "LLMClient",
        factory,
    )

    monkeypatch.setattr(
        c,
        "settings",
        SimpleNamespace(llm_model=modele),
    )

    print("\n=== TEST INTEGRATION T4 ===")
    print("Version CG fictive :", id_version)
    print("Clause 1 :", id_clause_1)
    print("Clause 2 :", id_clause_2)

    # ==================================================
    # 3. Exécution du vrai classifier
    # ==================================================

    c.analyze_pending(id_version)

    assert fake_llm.ask_json.call_count == 2

    print("[OK] Deux classifications simulees.")

    # ==================================================
    # 4. Vérification de la persistance Oracle
    # ==================================================

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            SELECT id_clause,
                   id_analyse,
                   score,
                   modele,
                   version_prompt
            FROM ANALYSE_TOXICITE
            WHERE id_clause IN (:c1, :c2)
            ORDER BY id_clause
        """, c1=id_clause_1, c2=id_clause_2)

        analyses = cur.fetchall()

        assert len(analyses) == 2

        scores = {
            row[0]: row[2]
            for row in analyses
        }

        # Vérification des scores attendus.

        assert scores[id_clause_1] == 2
        assert scores[id_clause_2] == 0

        # Vérification du modèle et de la version du prompt.

        for row in analyses:
            assert row[3] == modele
            assert row[4] == c.PROMPT_VERSION

        print("[OK] Deux analyses enregistrees.")
        print("[OK] Scores enregistres :", scores)

        # ==================================================
        # 5. Vérification des six évaluations par analyse
        # ==================================================

        for analyse in analyses:

            id_analyse = analyse[1]
            score_attendu = analyse[2]

            cur.execute("""
                SELECT COUNT(*),
                       COUNT(DISTINCT id_critere),
                       SUM(
                           CASE
                               WHEN resultat = 'OUI' THEN 1
                               ELSE 0
                           END
                       )
                FROM EVALUER
                WHERE id_analyse = :a
            """, a=id_analyse)

            total, distincts, positifs = cur.fetchone()

            assert total == 6
            assert distincts == 6
            assert positifs == score_attendu

            print(
                f"[OK] Analyse {id_analyse} : "
                f"{total} evaluations, score {positifs}."
            )

        # ==================================================
        # 6. Vérification automatique de V_SCORE_CLAUSE
        # ==================================================

        cur.execute("""
            SELECT *
            FROM V_SCORE_CLAUSE
            WHERE id_clause IN (:c1, :c2)
        """, c1=id_clause_1, c2=id_clause_2)

        colonnes = [
            item[0]
            for item in cur.description
        ]

        lignes = cur.fetchall()

        assert len(lignes) == 2

        print("\n=== V_SCORE_CLAUSE ===")
        print("Colonnes :", colonnes)

        clauses_verifiees = set()

        for ligne in lignes:

            resultat = dict(zip(colonnes, ligne))

            id_clause = resultat["ID_CLAUSE"]

            score_enregistre = resultat[
                "SCORE_ENREGISTRE"
            ]

            score_recalcule = resultat[
                "SCORE_RECALCULE"
            ]

            score_attendu = scores[id_clause]

            # Les trois scores doivent être identiques.

            assert (
                score_enregistre
                == score_recalcule
                == score_attendu
            ), (
                f"Incoherence du score pour la clause "
                f"{id_clause} : "
                f"enregistre={score_enregistre}, "
                f"recalcule={score_recalcule}, "
                f"attendu={score_attendu}"
            )

            clauses_verifiees.add(id_clause)

            print(
                f"[OK] Clause {id_clause} : "
                f"score enregistre={score_enregistre}, "
                f"score recalcule={score_recalcule}, "
                f"score attendu={score_attendu}."
            )

        assert clauses_verifiees == {
            id_clause_1,
            id_clause_2,
        }

        print("[OK] Coherence de V_SCORE_CLAUSE validee.")

    # ==================================================
    # 7. Relance et vérification de la réutilisation
    # ==================================================

    c.analyze_pending(id_version)

    assert fake_llm.ask_json.call_count == 2

    assert factory.call_count == 1

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            SELECT COUNT(*)
            FROM ANALYSE_TOXICITE
            WHERE id_clause IN (:c1, :c2)
        """, c1=id_clause_1, c2=id_clause_2)

        assert cur.fetchone()[0] == 2

        # Vérification de l'absence d'évaluations dupliquées.

        cur.execute("""
            SELECT COUNT(*)
            FROM EVALUER
            WHERE id_analyse IN (
                SELECT id_analyse
                FROM ANALYSE_TOXICITE
                WHERE id_clause IN (:c1, :c2)
            )
        """, c1=id_clause_1, c2=id_clause_2)

        assert cur.fetchone()[0] == 12

    print("[OK] Aucun nouvel appel LLM.")
    print("[OK] Aucune analyse dupliquee.")
    print("[OK] Aucune evaluation dupliquee.")
    print("[OK] Integration Oracle validee.")
