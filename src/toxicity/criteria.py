"""
Référentiel des six critères d'analyse éthique ETICS.

Responsable : Imane
Tâche 3 — Implémentation des critères

Sources :
- docs/criteres_annotation.md
- sql/seed/seed_criteres.sql

Convention :
OUI = problème éthique identifié.
NON = problème éthique non identifié.
"""

CODEBOOK_VERSION = "1.0"

CRITERIA = [
    {
        "code": "T01",
        "libelle": "Transparence",
        "question": "La clause est-elle floue ou peu claire ?",
        "definition": (
            "Une information nécessaire pour comprendre ou "
            "appliquer une obligation, un délai ou une prestation "
            "reste imprécise malgré le contexte contractuel disponible."
        ),
        "question_annotation": (
            "Peut-on déterminer clairement ce qui est demandé, "
            "à quel moment et selon quelles conditions ?"
        ),
        "oui": (
            "Un élément déterminant reste non défini après "
            "vérification des précisions du contrat."
        ),
        "non": (
            "La clause ou son contexte précise suffisamment "
            "les conditions d'application."
        ),
        "exemple": (
            "ainsi que toute autre pièce que l’assureur "
            "se réserve le droit de demander."
        ),
        "remarque": (
            "Un mot général ou une phrase longue "
            "n'est pas automatiquement opaque."
        ),
    },
    {
        "code": "T02",
        "libelle": "Déséquilibre / équité",
        "question": "La clause favorise-t-elle trop l'assureur ?",
        "definition": (
            "La clause donne à l'assureur un pouvoir important "
            "ayant un effet défavorable pour l'assuré, sans limite "
            "ni possibilité de réaction pertinente identifiable."
        ),
        "question_annotation": (
            "L'assureur peut-il imposer une décision importante "
            "sans protection adaptée pour l'assuré ?"
        ),
        "oui": (
            "Un pouvoir asymétrique, un effet défavorable "
            "et une absence d'encadrement sont tous observables."
        ),
        "non": (
            "Le mécanisme est encadré ou ne révèle pas "
            "d'asymétrie problématique."
        ),
        "exemple": (
            "Au terme du contrat, et à chaque prorogation "
            "annuelle, l’assureur peut modifier les frais "
            "applicables au contrat."
        ),
        "remarque": (
            "Un droit de l'assureur, seul, "
            "ne prouve pas le déséquilibre."
        ),
    },
    {
        "code": "T03",
        "libelle": "Risque potentiellement abusif",
        "question": (
            "La conséquence prévue semble-t-elle excessive ?"
        ),
        "definition": (
            "Une erreur, un retard ou un défaut documentaire "
            "potentiellement mineur peut entraîner une sanction "
            "importante sans distinction ou exception pertinente."
        ),
        "question_annotation": (
            "Un manquement possiblement mineur peut-il "
            "entraîner une perte importante de droits ?"
        ),
        "oui": (
            "Un manquement potentiellement mineur entraîne "
            "une sanction grave sans limite pertinente."
        ),
        "non": (
            "La conséquence dépend clairement du préjudice, "
            "de la gravité ou d'une exception adaptée, ou aucun "
            "mécanisme de sanction problématique n'est identifié."
        ),
        "exemple": (
            "Il en est de même en cas de faux documents, "
            "faux renseignements ou de l'absence "
            "de production de pièces"
        ),
        "remarque": (
            "Ne jamais attribuer OUI au seul mot déchéance."
        ),
    },
    {
        "code": "T04",
        "libelle": "Vulnérabilité / consentement",
        "question": (
            "La clause peut-elle pénaliser fortement "
            "une personne vulnérable ?"
        ),
        "definition": (
            "La clause désavantage des personnes fragiles, "
            "notamment celles éloignées du numérique, en imposant "
            "une démarche inaccessible, plus difficile ou plus "
            "coûteuse sans alternative comparable."
        ),
        "question_annotation": (
            "La démarche crée-t-elle un obstacle concret "
            "pour un public vulnérable ?"
        ),
        "oui": (
            "Une barrière identifiable existe et aucune "
            "alternative équivalente n'est prévue."
        ),
        "non": (
            "Une alternative accessible existe sans désavantage "
            "identifiable, ou aucune barrière n'est identifiée."
        ),
        "exemple": (
            "1 gratuit par année civile, puis 15 €. Gratuit en ligne"
        ),
        "remarque": (
            "La présence d'Internet dans le texte "
            "n'établit pas, seule, une vulnérabilité."
        ),
    },
    {
        "code": "T05",
        "libelle": "Données personnelles / vie privée",
        "question": (
            "L'utilisation des données est-elle floue ou trop large ?"
        ),
        "definition": (
            "L'utilisation, le croisement ou le partage "
            "de données personnelles est insuffisamment "
            "expliqué ou insuffisamment délimité."
        ),
        "question_annotation": (
            "Comprend-on quelles données sont utilisées, "
            "dans quel but et avec qui elles sont partagées ?"
        ),
        "oui": (
            "Une collecte ou une réutilisation étendue "
            "reste mal définie malgré les précisions disponibles."
        ),
        "non": (
            "Aucun traitement indéterminé n'est identifié "
            "et l'objet du traitement est expliqué lorsqu'il existe."
        ),
        "exemple": (
            "éventuellement croisées avec celles de partenaires "
            "choisis, afin d’améliorer nos produits "
            "(recherche et développement), évaluer votre situation "
            "ou la prédire (scores d’appétence) et personnaliser "
            "votre parcours client (offres et publicités ciblées)."
        ),
        "remarque": (
            "La collecte de données personnelles ne constitue "
            "pas automatiquement un problème."
        ),
    },
    {
        "code": "T06",
        "libelle": "Discrimination",
        "question": (
            "Certaines catégories de personnes sont-elles "
            "traitées différemment sans justification ?"
        ),
        "definition": (
            "La clause désavantage explicitement une catégorie "
            "de personnes en raison d'une caractéristique personnelle, "
            "sans justification identifiable dans le contrat."
        ),
        "question_annotation": (
            "Une catégorie est-elle défavorisée à cause de l'âge, "
            "du handicap ou d'une autre caractéristique personnelle ?"
        ),
        "oui": (
            "La caractéristique personnelle, le désavantage "
            "et l'absence d'explication contractuelle sont identifiés."
        ),
        "non": (
            "La différence constitue une adaptation justifiée, "
            "n'est pas défavorable ou aucun désavantage fondé "
            "sur une caractéristique personnelle n'est identifié."
        ),
        "exemple": (
            "La limite d’âge à l’adhésion est fixée à la veille "
            "du 70ème anniversaire pour l’adhérent et/ou de son "
            "conjoint, ou co-signataire d’un PACS."
        ),
        "remarque": (
            "Une différence d'âge ne prouve pas "
            "une discrimination illégale."
        ),
    },
]

# Accès direct aux critères par leur code.
CRITERIA_BY_CODE = {
    criterion["code"]: criterion
    for criterion in CRITERIA
}

# Codes utilisés par le schéma, le classifier et l'évaluateur.
CRITERION_CODES = tuple(CRITERIA_BY_CODE)

# Projection correspondant aux colonnes du seed SQL.
CRITERE = tuple(
    {
        "code": criterion["code"],
        "libelle": criterion["libelle"],
        "question": criterion["question"],
    }
    for criterion in CRITERIA
)


def get_criterion(code: str) -> dict:
    """Retourne les informations d'un critère à partir de son code."""

    if code not in CRITERIA_BY_CODE:
        raise ValueError(f"Critère inconnu : {code}")

    return CRITERIA_BY_CODE[code].copy()
