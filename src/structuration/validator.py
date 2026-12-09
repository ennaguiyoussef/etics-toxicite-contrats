"""
Contrôles factuels : vérifie que les extractions correspondent au PDF.

Responsable : Ayoub - Tâche 6.
"""

import re
import unicodedata
from difflib import SequenceMatcher


SEUIL_SIMILARITE = 0.98

# Seuils de classement d'une clause suspecte (taux de couverture).
SEUIL_QUASI_IDENTIQUE = 0.90
SEUIL_PARTIELLE = 0.50

# Marqueurs de pages insérés par l'ingestion : ils ne font pas
# partie du texte du contrat.
_MARQUEUR_PAGE = re.compile(r"\[\[PAGE\s+\d+\]\]")


def _normaliser(texte: str) -> str:
    """Normalise le texte pour comparer les contenus malgré le formatage."""

    texte = _MARQUEUR_PAGE.sub(" ", texte)

    texte = unicodedata.normalize("NFKD", texte.casefold())
    texte = "".join(
        caractere
        for caractere in texte
        if not unicodedata.combining(caractere)
    )

    # Réunit les mots coupés en fin de ligne par un tiret.
    texte = re.sub(r"[-‐‑]\s*\n\s*", "", texte)

    # Ignore les différences d'espaces et de ponctuation.
    texte = re.sub(r"[\W_]+", "", texte, flags=re.UNICODE)

    return texte


class _SourceNormalisee:
    """
    Texte source normalisé une seule fois, avec un index de n-grammes
    pour accélérer la recherche approchée.
    """

    TAILLE_GRAMME = 8

    def __init__(self, texte: str):
        self.texte = _normaliser(texte)
        self._index = None

    def _construire_index(self) -> dict:
        index = {}
        taille = self.TAILLE_GRAMME
        texte = self.texte

        for position in range(len(texte) - taille + 1):
            index.setdefault(texte[position:position + taille], []).append(
                position
            )

        return index

    def _index_pret(self) -> dict:
        if self._index is None:
            self._index = self._construire_index()

        return self._index

    def contient(self, element_normalise: str) -> bool:
        """Correspondance exacte, puis approchée (>= SEUIL_SIMILARITE)."""

        if not element_normalise:
            return False

        if element_normalise in self.texte:
            return True

        longueur = len(element_normalise)

        if longueur > len(self.texte):
            return False

        if longueur < self.TAILLE_GRAMME * 2:
            # Trop court pour une recherche approchée fiable.
            return False

        index = self._index_pret()

        # Positions candidates : celles où un n-gramme de l'élément
        # (pris tous les n caractères) apparaît dans la source.
        taille = self.TAILLE_GRAMME
        candidats = set()

        for decalage in range(0, longueur - taille + 1, taille):
            gramme = element_normalise[decalage:decalage + taille]

            for position in index.get(gramme, ()):
                debut = position - decalage

                if 0 <= debut <= len(self.texte) - longueur:
                    candidats.add(debut)

        # Limite le nombre de comparaisons coûteuses.
        for debut in sorted(candidats)[:200]:
            fenetre = self.texte[debut:debut + longueur]

            if SequenceMatcher(
                None, element_normalise, fenetre
            ).ratio() >= SEUIL_SIMILARITE:
                return True

        return False

    def taux_couverture(self, element_normalise: str) -> float:
        """
        Part des n-grammes de l'élément qui existent dans la source
        (1.0 = intégralement présent, 0.0 = rien en commun).
        """

        if not element_normalise:
            return 0.0

        if element_normalise in self.texte:
            return 1.0

        taille = self.TAILLE_GRAMME

        if len(element_normalise) < taille:
            return 0.0

        index = self._index_pret()

        grammes = [
            element_normalise[position:position + taille]
            for position in range(len(element_normalise) - taille + 1)
        ]

        trouves = sum(1 for gramme in grammes if gramme in index)

        return trouves / len(grammes)


def _preparer_source(texte):
    """Accepte un texte brut ou une source déjà préparée."""

    if isinstance(texte, _SourceNormalisee):
        return texte

    return _SourceNormalisee(texte)


def _texte_present(element: str, source) -> bool:
    """
    Vérifie la présence d'un texte dans la source.

    Accepte une correspondance normalisée exacte ou une
    correspondance très proche (98 % minimum).
    """

    return _preparer_source(source).contient(_normaliser(element))


def _titre_ignore(titre, motifs) -> bool:
    """Vrai si le titre contient l'un des motifs à ignorer."""

    if not titre or not motifs:
        return False

    titre_normalise = _normaliser(titre)

    return any(
        _normaliser(motif) in titre_normalise
        for motif in motifs
        if motif
    )


def _extraire_numeros_pages(texte: str) -> list[int]:
    """Extrait les numéros des marqueurs [[PAGE n]]."""

    return [
        int(numero)
        for numero in re.findall(
            r"\[\[PAGE\s+(\d+)\]\]",
            texte
        )
    ]


def validate_cp(cp, texte: str) -> list[str]:
    """
    Vérifie les informations extraites du contrat particulier.

    Returns:
        Liste des problèmes détectés. Liste vide si tout est valide.
    """

    problemes = []

    if not isinstance(texte, str) or not texte.strip():
        return ["Validation CP impossible : texte source vide."]

    source = _preparer_source(texte)

    for champ in ("assureur", "produit"):
        valeur = getattr(cp, champ, None)

        if not isinstance(valeur, str) or not valeur.strip():
            problemes.append(
                f"Champ obligatoire absent ou vide : {champ}."
            )
        elif not _texte_present(valeur, source):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    for champ in ("reference_cg", "version_cg"):
        valeur = getattr(cp, champ, None)

        if valeur and not _texte_present(valeur, source):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    return problemes


def validate_cg_identity(identite, texte: str) -> list[str]:
    """
    Vérifie l'identité extraite des Conditions Générales.

    Returns:
        Liste des problèmes détectés. Liste vide si tout est valide.
    """

    problemes = []

    if not isinstance(texte, str) or not texte.strip():
        return ["Validation identité CG impossible : texte source vide."]

    source = _preparer_source(texte)

    for champ in ("assureur", "produit"):
        valeur = getattr(identite, champ, None)

        if not isinstance(valeur, str) or not valeur.strip():
            problemes.append(
                f"Champ obligatoire absent ou vide : {champ}."
            )
        elif not _texte_present(valeur, source):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    for champ in ("reference", "numero_version"):
        valeur = getattr(identite, champ, None)

        if valeur and not _texte_present(valeur, source):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    return problemes


def _valider_sections(
    sections: list,
    source,
    pages_disponibles: set[int],
    problemes: list[str],
    chemin: str = "sections",
    ignorer_titres=(),
) -> None:
    """Valide récursivement les sections, clauses et sous-sections."""

    for index, section in enumerate(sections):
        emplacement = f"{chemin}[{index}]"

        titre = getattr(section, "titre", None)

        # Section volontairement exclue du contrôle (ex. statuts).
        if _titre_ignore(titre, ignorer_titres):
            continue

        if titre and not _texte_present(titre, source):
            problemes.append(
                f"{emplacement} : titre absent du document source."
            )

        page_debut = getattr(section, "page_debut", None)
        page_fin = getattr(section, "page_fin", None)

        if page_debut is not None:
            if page_debut not in pages_disponibles:
                problemes.append(
                    f"{emplacement} : page_debut {page_debut} "
                    "absente du document."
                )

        if page_fin is not None:
            if page_fin not in pages_disponibles:
                problemes.append(
                    f"{emplacement} : page_fin {page_fin} "
                    "absente du document."
                )

        if (
            page_debut is not None
            and page_fin is not None
            and page_fin < page_debut
        ):
            problemes.append(
                f"{emplacement} : page_fin est inférieure à page_debut."
            )

        clauses = getattr(section, "clauses", []) or []

        for index_clause, clause in enumerate(clauses):
            emplacement_clause = (
                f"{emplacement}.clauses[{index_clause}]"
            )

            texte_clause = getattr(clause, "texte", None)

            if not isinstance(texte_clause, str) or not texte_clause.strip():
                problemes.append(
                    f"{emplacement_clause} : texte de clause vide."
                )
                continue

            if not _texte_present(texte_clause, source):
                problemes.append(
                    f"{emplacement_clause} : clause absente ou "
                    "différente du document source."
                )

        sous_sections = getattr(section, "sous_sections", []) or []

        _valider_sections(
            sous_sections,
            source,
            pages_disponibles,
            problemes,
            chemin=f"{emplacement}.sous_sections",
            ignorer_titres=ignorer_titres,
        )


def validate_structure(
    sections: list,
    texte: str,
    ignorer_titres=(),
) -> list[str]:
    """
    Vérifie la fidélité de la structure extraite par rapport au PDF.

    Args:
        sections: sections extraites (avec clauses et sous-sections).
        texte: texte source avec marqueurs [[PAGE n]].
        ignorer_titres: motifs de titres à exclure du contrôle
            (ex. ("STATUTS",) pour ignorer les statuts de l'assureur).

    Returns:
        Liste des problèmes détectés. Liste vide si tout est valide.
    """

    problemes = []

    if not isinstance(texte, str) or not texte.strip():
        return ["Validation structure impossible : texte source vide."]

    if not sections:
        return ["Aucune section extraite du document."]

    numeros_pages = _extraire_numeros_pages(texte)

    if not numeros_pages:
        return [
            "Impossible de vérifier les pages : "
            "aucun marqueur [[PAGE n]] trouvé."
        ]

    pages_disponibles = set(numeros_pages)

    # La source est normalisée une seule fois pour tout le document.
    source = _SourceNormalisee(texte)

    _valider_sections(
        sections,
        source,
        pages_disponibles,
        problemes,
        ignorer_titres=ignorer_titres,
    )

    return problemes


def _classer_taux(taux: float) -> str:
    """Classe une clause suspecte selon son taux de couverture."""

    if taux >= SEUIL_QUASI_IDENTIQUE:
        return "quasi_identique"

    if taux >= SEUIL_PARTIELLE:
        return "partielle"

    return "differente"


def _analyser_sections(
    sections: list,
    source: _SourceNormalisee,
    resultats: list[dict],
    chemin: str = "sections",
    ignorer_titres=(),
) -> None:
    """Parcourt les sections et note les clauses non retrouvées."""

    for index, section in enumerate(sections):
        emplacement = f"{chemin}[{index}]"

        titre = getattr(section, "titre", None)

        if _titre_ignore(titre, ignorer_titres):
            continue

        for index_clause, clause in enumerate(
            getattr(section, "clauses", []) or []
        ):
            texte_clause = getattr(clause, "texte", None)

            if not isinstance(texte_clause, str) or not texte_clause.strip():
                continue

            if _texte_present(texte_clause, source):
                continue

            taux = source.taux_couverture(_normaliser(texte_clause))

            resultats.append(
                {
                    "chemin": f"{emplacement}.clauses[{index_clause}]",
                    "section": titre,
                    "taux": round(taux, 3),
                    "categorie": _classer_taux(taux),
                    "texte": texte_clause,
                }
            )

        _analyser_sections(
            getattr(section, "sous_sections", []) or [],
            source,
            resultats,
            chemin=f"{emplacement}.sous_sections",
            ignorer_titres=ignorer_titres,
        )


def analyser_structure(
    sections: list,
    texte: str,
    ignorer_titres=(),
) -> list[dict]:
    """
    Détaille les clauses non retrouvées dans le document source.

    Chaque élément contient : chemin, section, taux (0 à 1),
    categorie ("quasi_identique", "partielle" ou "differente") et texte.
    Les résultats sont triés du taux le plus faible au plus élevé.
    """

    if not isinstance(texte, str) or not texte.strip() or not sections:
        return []

    source = _SourceNormalisee(texte)
    resultats: list[dict] = []

    _analyser_sections(
        sections,
        source,
        resultats,
        ignorer_titres=ignorer_titres,
    )

    return sorted(resultats, key=lambda element: element["taux"])