
"""
Retire les données personnelles avant tout appel au LLM.

Responsable : Ayoub - Tâche 6.
"""

import re
import unicodedata


REMPLACEMENT = "[DONNEE_PERSONNELLE_MASQUEE]"


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

# Numéros de téléphone : exige au moins 8 chiffres au total.
TELEPHONE_PATTERN = re.compile(
    r"(?<![\w-])(?:\+|00)?\d{1,3}[\s.-]?"
    r"(?:\(?\d{1,4}\)?[\s.-]?){2,5}\d{2,4}(?!\w)"
)

# Identifiants personnels : ne pas capturer les références alphanumériques.
IDENTIFIANT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9-])"
    r"(?:[A-Z]{1,2}\s?\d{5,8}|\d{13,15})"
    r"(?![A-Za-z0-9-])",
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

# Cas de texte libre explicitement identifié comme souscripteur.
NOM_SOUSCRIPTEUR_PATTERN = re.compile(
    r"(?i:(\b(?:le|la)\s+souscripteur(?:trice)?\s+))"
    r"([A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ'-]+"
    r"(?:\s+[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ'-]+){1,2})"
)

ADRESSE_TEXTE_LIBRE_PATTERN = re.compile(
    r"(?i)(\b(?:habite|demeure|réside)\s+au\s+)"
    r"(\d{1,5}\s+"
    r"(?:rue|avenue|boulevard|bd|route|chemin|"
    r"place|impasse)\s+"
    r"[\wÀ-ÿ'-]+(?:\s+[\wÀ-ÿ'-]+){0,4})"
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

    # Masquer certains noms et adresses dans le texte libre.
    texte = NOM_SOUSCRIPTEUR_PATTERN.sub(
        lambda match: match.group(1) + REMPLACEMENT,
        texte
    )

    texte = ADRESSE_TEXTE_LIBRE_PATTERN.sub(
        lambda match: match.group(1) + REMPLACEMENT,
        texte
    )

    # Masquer les adresses électroniques.
    texte = EMAIL_PATTERN.sub(REMPLACEMENT, texte)

    # Masquer les numéros de téléphone.
    texte = TELEPHONE_PATTERN.sub(REMPLACEMENT, texte)

    # Masquer les numéros d'identification isolés.
    texte = IDENTIFIANT_PATTERN.sub(REMPLACEMENT, texte)

    return texte
