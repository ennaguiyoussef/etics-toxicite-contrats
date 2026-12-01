
"""
Retire les données personnelles avant tout appel au LLM.

Responsable : Ayoub - Tâche 6.
"""

import re


REMPLACEMENT = "[DONNEE_PERSONNELLE_MASQUEE]"


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

TELEPHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+|00)?\d{1,3}[\s.-]?"
    r"(?:\(?\d{1,4}\)?[\s.-]?){2,5}\d{2,4}(?!\w)"
)

IDENTIFIANT_PATTERN = re.compile(
    r"\b(?:[A-Z]{1,2}\s?\d{5,8}|\d{13,15})\b",
    re.IGNORECASE
)

CHAMPS_PERSONNELS_PATTERN = re.compile(
    r"(?im)"
    r"^(\s*(?:"
    r"nom(?:\s+et\s+prénom)?"
    r"(?:\s+du\s+(?:souscripteur|client|titulaire))?"
    r"|prénom"
    r"|adresse(?:\s+personnelle)?"
    r"|domicile"
    r"|téléphone"
    r"|portable"
    r"|mobile"
    r"|courriel"
    r"|e-mail"
    r"|email"
    r"|date\s+de\s+naissance"
    r"|lieu\s+de\s+naissance"
    r"|cin"
    r"|cnie"
    r"|passeport"
    r"|numéro\s+de\s+sécurité\s+sociale"
    r"|n°\s*(?:de\s+)?sécurité\s+sociale"
    r")\s*[:：]\s*)(.+)$"
)


def remove_personal_data(texte: str) -> str:
    """
    Masque les données personnelles identifiables.

    Les libellés sont conservés pour préserver le contexte.
    """

    if not isinstance(texte, str):
        raise TypeError("Le texte à anonymiser doit être une chaîne.")

    if not texte:
        return texte

    # Masquer les valeurs des champs personnels.
    texte = CHAMPS_PERSONNELS_PATTERN.sub(
        lambda match: match.group(1) + REMPLACEMENT,
        texte
    )

    # Masquer les adresses électroniques.
    texte = EMAIL_PATTERN.sub(REMPLACEMENT, texte)

    # Masquer les numéros de téléphone.
    texte = TELEPHONE_PATTERN.sub(REMPLACEMENT, texte)

    # Masquer les numéros d'identification.
    texte = IDENTIFIANT_PATTERN.sub(REMPLACEMENT, texte)

    return texte
