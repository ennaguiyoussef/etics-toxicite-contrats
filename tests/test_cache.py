"""Tests unitaires du cache ETICS — Tâche 5.

Aucune connexion Oracle réelle.
Aucun appel LLM.
"""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.toxicity import cache
from src.toxicity import classifier


def make_clause():
    return {
        "id_clause": 1,
        "texte": "Le sinistre doit être déclaré sous cinq jours.",
        "titre_section": "Obligations",
        "reference": "Article 1",
    }


@pytest.fixture
def env(monkeypatch):

    state = SimpleNamespace()

    state.conn = Mock()

    state.settings = SimpleNamespace(
        llm_model="test-model"
    )

    state.document = Mock(return_value={
        "id_version": 7,
        "type_document": "CG",
        "hash_contenu": "a" * 64,
    })

    state.clauses = Mock(
        return_value=[make_clause()]
    )

    state.pending = Mock(
        return_value=[]
    )

    state.llm = Mock()

    monkeypatch.setattr(
        cache,
        "settings",
        state.settings,
    )

    monkeypatch.setattr(
        cache.document_repository,
        "get_version",
        state.document,
    )

    monkeypatch.setattr(
        cache.clause_repository,
        "list_clauses",
        state.clauses,
    )

    monkeypatch.setattr(
        cache.clause_repository,
        "list_clauses_sans_analyse",
        state.pending,
    )

    monkeypatch.setattr(
        classifier,
        "LLMClient",
        state.llm,
    )

    return state


# ==================================================
# 1. Cache compatible
# ==================================================

def test_cg_reusable(env):

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is True

    env.pending.assert_called_once_with(
        env.conn,
        7,
        "test-model",
        classifier.PROMPT_VERSION,
    )

    env.llm.assert_not_called()


# ==================================================
# 2. Analyses manquantes
# ==================================================

def test_pending_clauses(env):

    env.pending.return_value = [
        make_clause()
    ]

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.llm.assert_not_called()


def test_cg_without_clauses(env):

    env.clauses.return_value = []

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.pending.assert_not_called()


# ==================================================
# 3. Vérification du document
# ==================================================

def test_unknown_version(env):

    env.document.return_value = None

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.clauses.assert_not_called()
    env.pending.assert_not_called()


@pytest.mark.parametrize(
    "kind",
    ["CP", "ANNEXE", "NOTICE", "AVENANT", None],
)
def test_non_cg_document(env, kind):

    env.document.return_value[
        "type_document"
    ] = kind

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.clauses.assert_not_called()


@pytest.mark.parametrize(
    "identifier",
    [0, -1, None, "7", True, 7.5],
)
def test_invalid_version_id(env, identifier):

    assert cache.is_cg_reusable(
        env.conn, identifier
    ) is False

    env.document.assert_not_called()


# ==================================================
# 4. Vérification du hash
# ==================================================

@pytest.mark.parametrize(
    "value",
    [None, "", "abc", "z" * 64, 123],
)
def test_invalid_hash(env, value):

    env.document.return_value[
        "hash_contenu"
    ] = value

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.pending.assert_not_called()


def test_new_document_version(env):

    env.document.side_effect = (
        lambda conn, version_id: {
            "id_version": version_id,
            "type_document": "CG",
            "hash_contenu": (
                "a" * 64 if version_id == 7
                else "b" * 64
            ),
        }
    )

    env.pending.side_effect = (
        lambda conn, version_id, modele, prompt:
        [] if version_id == 7
        else [make_clause()]
    )

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is True

    assert cache.is_cg_reusable(
        env.conn, 8
    ) is False


# ==================================================
# 5. Changement du modèle LLM
# ==================================================

def test_model_change(env):

    env.pending.side_effect = (
        lambda conn, version_id, modele, prompt:
        [] if modele == "test-model"
        else [make_clause()]
    )

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is True

    env.settings.llm_model = "new-model"

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.llm.assert_not_called()


@pytest.mark.parametrize(
    "modele",
    ["", " ", None],
)
def test_missing_model(env, modele):

    env.settings.llm_model = modele

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.document.assert_not_called()


# ==================================================
# 6. Changement de version du prompt
# ==================================================

def test_prompt_change(env, monkeypatch):

    ancienne_version = classifier.PROMPT_VERSION

    env.pending.side_effect = (
        lambda conn, version_id, modele, prompt:
        [] if prompt == ancienne_version
        else [make_clause()]
    )

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is True

    monkeypatch.setattr(
        classifier,
        "PROMPT_VERSION",
        "2.0-test",
    )

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.llm.assert_not_called()


def test_missing_prompt_version(env, monkeypatch):

    monkeypatch.setattr(
        classifier,
        "PROMPT_VERSION",
        "",
    )

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.document.assert_not_called()


# ==================================================
# 7. Contrôle du périmètre documentaire
# ==================================================

@pytest.mark.parametrize(
    "titre",
    [
        "Annexe 1",
        "Conditions particulières",
        "Notice",
        "Sommaire",
    ],
)
def test_suspect_section(env, titre):

    clause = make_clause()

    clause["titre_section"] = titre

    env.clauses.return_value = [clause]

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False

    env.pending.assert_not_called()
    env.llm.assert_not_called()


def test_valid_guarantee_table(env):

    clause = make_clause()

    clause["titre_section"] = "Tableau des garanties"

    env.clauses.return_value = [clause]

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is True


def test_empty_clause_text(env):

    clause = make_clause()

    clause["texte"] = ""

    env.clauses.return_value = [clause]

    assert cache.is_cg_reusable(
        env.conn, 7
    ) is False


# ==================================================
# 8. Gestion des erreurs Oracle
# ==================================================

def test_database_error_is_propagated(env):

    env.document.side_effect = RuntimeError(
        "Oracle indisponible"
    )

    with pytest.raises(
        RuntimeError,
        match="Oracle indisponible",
    ):
        cache.is_cg_reusable(
            env.conn, 7
        )

    env.llm.assert_not_called()


# ==================================================
# 9. Vérification du fonctionnement sans LLM
# ==================================================

def test_no_llm_call(env):

    cache.is_cg_reusable(
        env.conn, 7
    )

    env.llm.assert_not_called()
