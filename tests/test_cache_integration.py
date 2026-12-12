"""Test d'intégration du cache ETICS — Tâche 5.

Oracle réel, LLM simulé, aucun appel NVIDIA.
Réutilisation de la fixture d'intégration T4.
"""

from types import SimpleNamespace
from unittest.mock import Mock

from src.database.connection import get_connection
from src.toxicity import cache
from src.toxicity import classifier

from tests.test_classifier_integration import (
    cg_test,
    make_verdict,
)


def test_cache_oracle(cg_test, monkeypatch):

    id_version, id_clause_1, id_clause_2 = cg_test

    modele_initial = "etics-test-cache"
    prompt_initial = classifier.PROMPT_VERSION

    configuration = SimpleNamespace(
        llm_model=modele_initial
    )

    fake_llm = SimpleNamespace(
        model=modele_initial,
        ask_json=Mock(side_effect=[
            make_verdict(["T01", "T03"]),
            make_verdict([]),
        ]),
    )

    factory = Mock(return_value=fake_llm)

    monkeypatch.setattr(
        classifier,
        "LLMClient",
        factory,
    )

    monkeypatch.setattr(
        classifier,
        "settings",
        configuration,
    )

    monkeypatch.setattr(
        cache,
        "settings",
        configuration,
    )

    print("\n=== TEST INTEGRATION CACHE T5 ===")

    # ==================================================
    # 1. Avant classification
    # ==================================================

    with get_connection() as conn:

        assert cache.is_cg_reusable(
            conn, id_version
        ) is False

    factory.assert_not_called()

    print("[OK] Avant classification : False")

    # ==================================================
    # 2. Classification avec LLM simule
    # ==================================================

    classifier.analyze_pending(id_version)

    assert fake_llm.ask_json.call_count == 2

    # ==================================================
    # 3. Apres classification
    # ==================================================

    with get_connection() as conn:

        assert cache.is_cg_reusable(
            conn, id_version
        ) is True

    print("[OK] Apres classification : True")

    # ==================================================
    # 4. Changement du modele
    # ==================================================

    configuration.llm_model = "etics-new-model"

    with get_connection() as conn:

        assert cache.is_cg_reusable(
            conn, id_version
        ) is False

    print("[OK] Nouveau modele : False")

    configuration.llm_model = modele_initial

    # ==================================================
    # 5. Changement de version du prompt
    # ==================================================

    monkeypatch.setattr(
        classifier,
        "PROMPT_VERSION",
        "2.0-test",
    )

    with get_connection() as conn:

        assert cache.is_cg_reusable(
            conn, id_version
        ) is False

    print("[OK] Nouveau prompt : False")

    # ==================================================
    # 6. Retour a la configuration initiale
    # ==================================================

    monkeypatch.setattr(
        classifier,
        "PROMPT_VERSION",
        prompt_initial,
    )

    with get_connection() as conn:

        assert cache.is_cg_reusable(
            conn, id_version
        ) is True

    print("[OK] Configuration initiale : True")

    # ==================================================
    # 7. Conservation des analyses
    # ==================================================

    with get_connection() as conn:

        cur = conn.cursor()

        cur.execute("""
            SELECT COUNT(*)
            FROM ANALYSE_TOXICITE
            WHERE id_clause IN (:c1, :c2)
        """, c1=id_clause_1, c2=id_clause_2)

        assert cur.fetchone()[0] == 2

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

    # ==================================================
    # 8. Aucun appel LLM supplementaire
    # ==================================================

    assert factory.call_count == 1
    assert fake_llm.ask_json.call_count == 2

    print("[OK] Historique conserve.")
    print("[OK] Aucune duplication.")
    print("[OK] Aucun appel LLM supplementaire.")
    print("[OK] Cache Oracle valide.")
