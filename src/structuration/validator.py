
"""
Contrôles factuels : vérifie que les extractions correspondent au PDF.

Responsable : Ayoub - Tâche 6.
"""

import re
import unicodedata
from difflib import SequenceMatcher


SEUIL_SIMILARITE = 0.98


def _normaliser(texte: str) -> str:
    """Normalise le texte pour comparer les contenus malgré le formatage."""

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


def _texte_present(element: str, source: str) -> bool:
    """
    Vérifie la présence d'un texte dans la source.

    Accepte une correspondance normalisée exacte ou une
    correspondance très proche (98 % minimum).
    """

    element_normalise = _normaliser(element)
    source_normalise = _normaliser(source)

    if not element_normalise:
        return False

    if element_normalise in source_normalise:
        return True

    longueur = len(element_normalise)

    if longueur > len(source_normalise):
        return False

    for debut in range(
        0,
        len(source_normalise) - longueur + 1,
        max(1, longueur // 10)
    ):
        fenetre = source_normalise[debut:debut + longueur]

        if SequenceMatcher(
            None, element_normalise, fenetre
        ).ratio() >= SEUIL_SIMILARITE:
            return True

    # Vérifie également la dernière fenêtre.
    fenetre = source_normalise[-longueur:]

    return SequenceMatcher(
        None, element_normalise, fenetre
    ).ratio() >= SEUIL_SIMILARITE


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

    for champ in ("assureur", "produit"):
        valeur = getattr(cp, champ, None)

        if not isinstance(valeur, str) or not valeur.strip():
            problemes.append(
                f"Champ obligatoire absent ou vide : {champ}."
            )
        elif not _texte_present(valeur, texte):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    for champ in ("reference_cg", "version_cg"):
        valeur = getattr(cp, champ, None)

        if valeur and not _texte_present(valeur, texte):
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

    for champ in ("assureur", "produit"):
        valeur = getattr(identite, champ, None)

        if not isinstance(valeur, str) or not valeur.strip():
            problemes.append(
                f"Champ obligatoire absent ou vide : {champ}."
            )
        elif not _texte_present(valeur, texte):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    for champ in ("reference", "numero_version"):
        valeur = getattr(identite, champ, None)

        if valeur and not _texte_present(valeur, texte):
            problemes.append(
                f"La valeur extraite de '{champ}' est absente du document."
            )

    return problemes


def _valider_sections(
    sections: list,
    texte: str,
    pages_disponibles: set[int],
    problemes: list[str],
    chemin: str = "sections"
) -> None:
    """Valide récursivement les sections, clauses et sous-sections."""

    for index, section in enumerate(sections):
        emplacement = f"{chemin}[{index}]"

        titre = getattr(section, "titre", None)

        if titre and not _texte_present(titre, texte):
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

            if not _texte_present(texte_clause, texte):
                problemes.append(
                    f"{emplacement_clause} : clause absente ou "
                    "différente du document source."
                )

        sous_sections = getattr(section, "sous_sections", []) or []

        _valider_sections(
            sous_sections,
            texte,
            pages_disponibles,
            problemes,
            chemin=f"{emplacement}.sous_sections"
        )


def validate_structure(sections: list, texte: str) -> list[str]:
    """
    Vérifie la fidélité de la structure extraite par rapport au PDF.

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

    _valider_sections(
        sections,
        texte,
        pages_disponibles,
        problemes
    )

    return problemes
