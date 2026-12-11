"""Tests T4 sans API ni Oracle : les frontières externes sont simulées."""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.toxicity import classifier as c
from src.toxicity.schemas import ToxicityVerdict


def clause(n=1, **overrides):
    return {
        "id_clause": n,
        "texte": "Déclarer le sinistre dans les délais.",
        "titre_section": "Obligations",
        "reference": str(n),
        **overrides,
    }


def verdict():
    return ToxicityVerdict.model_validate({
        f"T0{i}": {
            "resultat": "oui" if i == 1 else "non",
            "justification": "Délai imprécis." if i == 1 else "",
        }
        for i in range(1, 7)
    })


@pytest.fixture
def env(monkeypatch):
    state = SimpleNamespace(
        active=False,
        commits=[],
        saved=[],
        pending=[clause(1), clause(2)],
    )

    @contextmanager
    def connection():
        assert not state.active
        state.active = True
        transaction = []

        try:
            yield transaction

        except Exception:
            state.commits.append("rollback")
            raise

        else:
            state.saved.extend(transaction)
            state.commits.append("commit")

        finally:
            state.active = False

    def ask(prompt, schema):
        assert not state.active
        assert schema is ToxicityVerdict
        return verdict()

    def save(conn, ident, modele, version, evaluations):
        assert state.active
        assert modele == "test-model"
        assert version == c.PROMPT_VERSION
        assert evaluations == verdict().evaluations()

        conn.append(ident)

        return ident

    state.llm = SimpleNamespace(
        model="test-model",
        ask_json=Mock(side_effect=ask),
    )

    state.factory = Mock(return_value=state.llm)

    state.version = Mock(
        return_value={"type_document": "CG"}
    )

    state.all = Mock(
        side_effect=lambda *_: [clause(1), clause(2)]
    )

    state.query = Mock(
        side_effect=lambda *_: [
            x for x in state.pending
            if x["id_clause"] not in state.saved
        ]
    )

    state.save = Mock(side_effect=save)

    monkeypatch.setattr(
        c, "get_connection", connection
    )

    monkeypatch.setattr(
        c, "settings",
        SimpleNamespace(llm_model="test-model")
    )

    monkeypatch.setattr(
        c, "LLMClient", state.factory
    )

    monkeypatch.setattr(
        c, "_charger_prompt", lambda: "PROMPT V1"
    )

    monkeypatch.setattr(
        c.document_repository,
        "get_version",
        state.version,
    )

    monkeypatch.setattr(
        c.clause_repository,
        "list_clauses",
        state.all,
    )

    monkeypatch.setattr(
        c.clause_repository,
        "list_clauses_sans_analyse",
        state.query,
    )

    monkeypatch.setattr(
        c.analysis_repository,
        "save_analyse",
        state.save,
    )

    return state


# ==================================================
# 1. Classification d'une clause
# ==================================================

def test_classify_clause(env):
    assert c.classify_clause(clause()).score == 1

    prompt, schema = env.llm.ask_json.call_args.args

    assert "PROMPT V1" in prompt
    assert clause()["texte"] in prompt
    assert schema is ToxicityVerdict

    env.save.assert_not_called()


# ==================================================
# 2. Vérification du périmètre documentaire
# ==================================================

@pytest.mark.parametrize(
    "title",
    [
        "Annexe 1",
        "Conditions particulières",
        "2. Notice",
        "Sommaire",
    ],
)
def test_suspect_title_rejected_before_llm(env, title):
    with pytest.raises(c.ToxicityScopeError):
        c.classify_clause(
            clause(titre_section=title)
        )

    env.factory.assert_not_called()


def test_guarantee_table_is_not_excluded(env):
    resultat = c.classify_clause(
        clause(titre_section="Tableau des garanties")
    )

    assert resultat.score == 1


@pytest.mark.parametrize(
    "kind",
    ["CP", "ANNEXE", "NOTICE", "AVENANT", None],
)
def test_non_cg_version(env, kind):
    env.version.return_value = (
        None if kind is None
        else {"type_document": kind}
    )

    with pytest.raises(c.ToxicityScopeError):
        c.analyze_pending(7)

    env.factory.assert_not_called()
    env.save.assert_not_called()


def test_suspect_section_blocks_entire_cg(env):
    env.all.side_effect = None

    env.all.return_value = [
        clause(1),
        clause(2, titre_section="Annexe 2"),
    ]

    with pytest.raises(c.ToxicityScopeError):
        c.analyze_pending(7)

    env.factory.assert_not_called()


def test_empty_clause(env):
    with pytest.raises(c.ToxicityAnalysisError):
        c.classify_clause(
            clause(texte="  ")
        )

    env.factory.assert_not_called()


# ==================================================
# 3. Persistance et reprise des analyses
# ==================================================

def test_pending_and_resume(env):
    assert c.analyze_pending(7) is None

    assert env.saved == [1, 2]
    assert env.llm.ask_json.call_count == 2

    assert env.commits == [
        "commit",
        "commit",
        "commit",
    ]

    assert env.query.call_args.args[1:] == (
        7,
        "test-model",
        c.PROMPT_VERSION,
    )

    # Une seconde exécution ne doit pas recalculer
    # les analyses déjà enregistrées.

    c.analyze_pending(7)

    assert env.llm.ask_json.call_count == 2
    assert env.factory.call_count == 1


def test_failure_stops_and_preserves_previous(env):
    env.llm.ask_json.side_effect = [
        verdict(),
        None,
    ]

    with pytest.raises(c.ToxicityAnalysisError):
        c.analyze_pending(7)

    assert env.saved == [1]

    # Simulation d'une reprise après échec.

    env.llm.ask_json.side_effect = None
    env.llm.ask_json.return_value = verdict()

    c.analyze_pending(7)

    assert env.saved == [1, 2]


# ==================================================
# 4. Gestion des erreurs Oracle
# ==================================================

def test_write_error_rolls_back(env):

    def fail(conn, *args):
        conn.append(1)
        raise RuntimeError("Échec EVALUER")

    env.save.side_effect = fail

    with pytest.raises(
        RuntimeError,
        match="Échec EVALUER",
    ):
        c.analyze_pending(7)

    assert env.saved == []
    assert env.commits[-1] == "rollback"
    assert env.llm.ask_json.call_count == 1


# ==================================================
# 5. Validation des justifications
# ==================================================

def test_long_justification_is_not_saved(env):
    data = verdict().model_dump()

    data["T01"]["justification"] = "x" * 1001

    env.llm.ask_json.side_effect = None

    env.llm.ask_json.return_value = (
        ToxicityVerdict.model_validate(data)
    )

    with pytest.raises(
        c.ToxicityAnalysisError,
        match="trop longue",
    ):
        c.analyze_pending(7)

    env.save.assert_not_called()


# ==================================================
# 6. Compatibilité avec document_repository.py
# ==================================================

def test_get_version_query():
    conn = Mock()

    cur = conn.cursor.return_value

    cur.description = [
        ("ID_VERSION",),
        ("TYPE_DOCUMENT",),
    ]

    cur.fetchall.return_value = [(7, "CG")]

    assert c.document_repository.get_version(
        conn, 7
    ) == {
        "id_version": 7,
        "type_document": "CG",
    }

    # Paramètre SQL utilisé dans l'implémentation
    # réelle de Youssef : id, et non v.

    assert cur.execute.call_args.kwargs == {"id": 7}

    # Vérification d'une version inexistante.

    cur.fetchall.return_value = []

    assert c.document_repository.get_version(
        conn, 8
    ) is None
