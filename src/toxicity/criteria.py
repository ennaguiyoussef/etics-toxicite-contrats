"""Les 4 criteres ethiques (cahier des charges du professeur)."""
from enum import Enum


class Criterion(str, Enum):
    MANQUE_TRANSPARENCE = "manque_transparence"
    DESEQUILIBRE_PARTIES = "desequilibre_parties"
    CLAUSE_ABUSIVE = "clause_abusive"
    DISCRIMINATION = "discrimination"


CRITERIA_DESCRIPTIONS = {
    Criterion.MANQUE_TRANSPARENCE: "Formulation vague ou conditions cachees, que l'assure ne peut pas comprendre ni anticiper.",
    Criterion.DESEQUILIBRE_PARTIES: "Droits ou obligations nettement plus favorables a l'assureur qu'a l'assure.",
    Criterion.CLAUSE_ABUSIVE: "Clause creant un desavantage excessif (resiliation unilaterale, exclusion arbitraire, etc.).",
    Criterion.DISCRIMINATION: "Traitement defavorable fonde sur l'age, l'etat de sante, le genre ou une situation vulnerable.",
}


def criteria_prompt_block() -> str:
    return "\n".join(f"- {c.value} : {d}" for c, d in CRITERIA_DESCRIPTIONS.items())
