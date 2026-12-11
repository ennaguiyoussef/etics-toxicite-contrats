"""MVP matching of General Conditions clauses against a policy's coverage.

This module deliberately keeps uncertain guarantee matches visible for review;
it does not treat a fuzzy match as a confirmed subscription.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from enum import Enum
from typing import Iterable, Optional


class StatutPertinence(str, Enum):
    APPLICABLE = "APPLICABLE"
    POTENTIELLEMENT_APPLICABLE = "POTENTIELLEMENT_APPLICABLE"


@dataclass(frozen=True)
class ClauseCG:
    id_clause: str
    categorie: str
    texte: str
    nom_garantie: Optional[str] = None


@dataclass(frozen=True)
class ContratCP:
    id_cp: str
    assureur: str
    garanties_souscrites: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ClauseSelectionnee:
    id_clause: str
    statut: StatutPertinence
    motif: str


# These are clear semantic equivalents commonly found across French policy
# wordings. Fuzzy matches beyond this explicit vocabulary remain uncertain.
_ALIASES: dict[str, str] = {
    "degat des eaux": "degats des eaux",
    "dommages des eaux": "degats des eaux",
    "dommage des eaux": "degats des eaux",
    "degat eau": "degats des eaux",
    "dommages causes par l eau": "degats des eaux",
    "responsabilite civile vie privee": "responsabilite civile",
    "rc vie privee": "responsabilite civile",
    "rc familiale": "responsabilite civile",
    "rc": "responsabilite civile",
    "vol et vandalisme": "vol",
    "vol vandalisme": "vol",
    "incendie et evenements assimiles": "incendie",
    "incendie evenements assimiles": "incendie",
    "bris de glace": "bris de glaces",
}

_GENERAL_CATEGORIES = {
    "exclusion_generale",
    "resiliation",
    "obligation",
    "franchise",
    "indemnisation",
    "delai_carence",
}


def _normalize(value: str) -> str:
    """Lowercase, remove accents, and normalize punctuation and whitespace."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", unaccented))


def _canonical_guarantee(value: str) -> str:
    normalized = _normalize(value)
    return _ALIASES.get(normalized, normalized)


def _similarity(left: str, right: str) -> float:
    """Return a conservative score combining phrase and token similarity."""
    phrase_score = SequenceMatcher(None, left, right).ratio()
    left_tokens, right_tokens = set(left.split()), set(right.split())
    union = left_tokens | right_tokens
    token_score = len(left_tokens & right_tokens) / len(union) if union else 0.0
    return max(phrase_score, token_score)


def _best_uncertain_match(guarantee: str, subscribed: list[str]) -> bool:
    """Whether a close, non-exact candidate should be surfaced for review."""
    target = _canonical_guarantee(guarantee)
    if len(target) < 4:
        return False

    scores = [
        _similarity(target, _canonical_guarantee(candidate))
        for candidate in subscribed
        if len(_canonical_guarantee(candidate)) >= 4
    ]
    if not scores:
        return False

    scores.sort(reverse=True)
    # A single close candidate is uncertain. If two candidates are similarly
    # close, the clause is also surfaced as uncertain rather than guessed.
    return scores[0] >= 0.72


def selectionner_clauses_pertinentes(
    clauses_cg: Iterable[ClauseCG], contrat_cp: ContratCP
) -> list[ClauseSelectionnee]:
    """Select CG clauses that apply, or may apply, to the supplied CP.

    General contractual clauses are always selected. A guarantee clause is
    selected as applicable for an exact or known-alias match, as potentially
    applicable for a close fuzzy match, and omitted when there is no plausible
    match.
    """
    subscribed = [
        guarantee.strip()
        for guarantee in contrat_cp.garanties_souscrites
        if guarantee and guarantee.strip()
    ]
    subscribed_canonical = {_canonical_guarantee(item) for item in subscribed}
    selected: list[ClauseSelectionnee] = []

    for clause in clauses_cg:
        category = _normalize(clause.categorie).replace(" ", "_")
        if category in _GENERAL_CATEGORIES:
            selected.append(
                ClauseSelectionnee(
                    id_clause=clause.id_clause,
                    statut=StatutPertinence.APPLICABLE,
                    motif="Clause générale transversale applicable à l'ensemble du contrat.",
                )
            )
            continue

        if category != "garantie" or not clause.nom_garantie:
            continue

        guarantee_name = clause.nom_garantie.strip()
        if not guarantee_name:
            continue

        if _canonical_guarantee(guarantee_name) in subscribed_canonical:
            selected.append(
                ClauseSelectionnee(
                    id_clause=clause.id_clause,
                    statut=StatutPertinence.APPLICABLE,
                    motif=f"Garantie '{guarantee_name}' explicitement souscrite dans le CP.",
                )
            )
        elif _best_uncertain_match(guarantee_name, subscribed):
            selected.append(
                ClauseSelectionnee(
                    id_clause=clause.id_clause,
                    statut=StatutPertinence.POTENTIELLEMENT_APPLICABLE,
                    motif="Rapprochement incertain avec les garanties souscrites dans le CP.",
                )
            )

    return selected


# Short alias for callers that prefer the wording used in the feature brief.
rapprocher_clauses = selectionner_clauses_pertinentes

