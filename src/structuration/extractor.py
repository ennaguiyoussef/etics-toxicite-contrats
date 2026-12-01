"""
Extraction LLM : extract_cp (CP) et extract_structure (CG).

Responsable : Ayoub - Tâches 4 et 5.
"""

import re
from pathlib import Path

from src.llm.client import LLMClient
from src.structuration.schemas import (
    CPExtracted,
    CGIdentityExtracted,
    StructureExtracted,
    SectionExtracted,
)


class DocumentExtractionError(ValueError):
    """Erreur lors de l'extraction des informations d'un document."""


# Nombre de pages envoyées au LLM dans chaque appel.
PAGES_PAR_CHUNK = 4


def extract_cp(texte: str) -> CPExtracted:
    """
    Extrait les informations d'un contrat particulier.

    Le texte doit être anonymisé avant tout appel au LLM.
    """

    if not isinstance(texte, str) or not texte.strip():
        raise DocumentExtractionError(
            "Impossible d'extraire le CP : texte vide."
        )

    prompt_path = (
        Path(__file__).parent
        / "prompts"
        / "extraction_cp_v1.txt"
    )

    if not prompt_path.is_file():
        raise DocumentExtractionError(
            f"Prompt d'extraction introuvable : {prompt_path}"
        )

    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = (
        f"{prompt_template}\n\n"
        "Voici le texte anonymisé du contrat particulier :\n\n"
        f"{texte}"
    )

    llm = LLMClient()
    resultat = llm.ask_json(prompt, CPExtracted)

    if resultat is None:
        raise DocumentExtractionError(
            "Échec de l'extraction du CP : le LLM n'a pas retourné "
            "une réponse JSON valide après deux tentatives."
        )

    if not resultat.assureur.strip():
        raise DocumentExtractionError(
            "Extraction impossible : assureur absent."
        )

    if not resultat.produit.strip():
        raise DocumentExtractionError(
            "Extraction impossible : produit absent."
        )

    return resultat


def extract_cg_identity(texte: str) -> CGIdentityExtracted:
    """
    Extrait l'identité d'une CG : assureur, produit,
    référence et numéro de version.

    Le texte doit être anonymisé avant tout appel au LLM.
    """

    if not isinstance(texte, str) or not texte.strip():
        raise DocumentExtractionError(
            "Impossible d'extraire l'identité de la CG : texte vide."
        )

    prompt_path = (
        Path(__file__).parent
        / "prompts"
        / "extraction_identite_cg_v1.txt"
    )

    if not prompt_path.is_file():
        raise DocumentExtractionError(
            f"Prompt d'extraction introuvable : {prompt_path}"
        )

    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = (
        f"{prompt_template}\n\n"
        "Voici le texte anonymisé des Conditions Générales :\n\n"
        f"{texte}"
    )

    llm = LLMClient()
    resultat = llm.ask_json(prompt, CGIdentityExtracted)

    if resultat is None:
        raise DocumentExtractionError(
            "Échec de l'extraction de l'identité de la CG : "
            "le LLM n'a pas retourné une réponse JSON valide."
        )

    if not resultat.assureur.strip():
        raise DocumentExtractionError(
            "Extraction impossible : assureur absent."
        )

    if not resultat.produit.strip():
        raise DocumentExtractionError(
            "Extraction impossible : produit absent."
        )

    return resultat

def _decouper_par_pages(texte: str) -> list[tuple[int, str]]:
    """
    Découpe le texte en pages en conservant les marqueurs [[PAGE n]].

    Returns:
        Liste de tuples (numero_page, contenu_page).
    """

    if not isinstance(texte, str) or not texte.strip():
        raise DocumentExtractionError(
            "Impossible de structurer la CG : texte vide."
        )

    marqueurs = list(
        re.finditer(r"\[\[PAGE\s+(\d+)\]\]", texte)
    )

    if not marqueurs:
        raise DocumentExtractionError(
            "Impossible de structurer la CG : aucun marqueur "
            "[[PAGE n]] trouvé dans le texte."
        )

    pages = []

    for index, marqueur in enumerate(marqueurs):
        numero_page = int(marqueur.group(1))

        debut = marqueur.end()

        if index + 1 < len(marqueurs):
            fin = marqueurs[index + 1].start()
        else:
            fin = len(texte)

        contenu = texte[debut:fin]

        if index == 0:
            contenu = texte[:marqueur.start()] + contenu

        if pages and numero_page <= pages[-1][0]:
            raise DocumentExtractionError(
                f"Numérotation des pages invalide : page {numero_page}."
            )

        pages.append((numero_page, contenu))

    return pages


def _creer_chunks(
    pages: list[tuple[int, str]],
) -> list[str]:
    """
    Regroupe les pages par blocs de PAGES_PAR_CHUNK.

    Les marqueurs de pages sont conservés dans chaque bloc.
    """

    chunks = []

    for debut in range(0, len(pages), PAGES_PAR_CHUNK):
        groupe = pages[debut:debut + PAGES_PAR_CHUNK]

        contenu_chunk = []

        for numero_page, contenu in groupe:
            contenu_chunk.append(
                f"[[PAGE {numero_page}]]\n{contenu}"
            )

        chunks.append("\n".join(contenu_chunk))

    return chunks


def extract_structure(texte: str) -> list[SectionExtracted]:
    """
    Extrait la structure hiérarchique des Conditions Générales.

    Le document est découpé en blocs de quatre pages.
    Le bloc précédent est fourni comme contexte uniquement.
    Seul le bloc courant doit être structuré.

    Returns:
        Liste de sections contenant leurs clauses et sous-sections.

    Raises:
        DocumentExtractionError: Si le texte est vide, les marqueurs
        de pages sont absents, le prompt manque ou le LLM échoue.
    """

    pages = _decouper_par_pages(texte)
    chunks = _creer_chunks(pages)

    prompt_path = (
        Path(__file__).parent
        / "prompts"
        / "structuration_cg_v1.txt"
    )

    if not prompt_path.is_file():
        raise DocumentExtractionError(
            f"Prompt de structuration introuvable : {prompt_path}"
        )

    prompt_template = prompt_path.read_text(encoding="utf-8")

    llm = LLMClient()
    toutes_les_sections = []

    for numero_chunk, chunk in enumerate(chunks, start=1):

        # Le bloc précédent sert uniquement à comprendre
        # la continuité éventuelle des sections.
        contexte_precedent = (
            chunks[numero_chunk - 2]
            if numero_chunk > 1
            else None
        )

        prompt = f"{prompt_template}\n\n"

        if contexte_precedent:
            prompt += (
                "CONTEXTE DE LA PARTIE PRÉCÉDENTE "
                "(INFORMATION UNIQUEMENT, NE PAS EXTRAIRE) :\n\n"
                f"{contexte_precedent}\n\n"
            )

        prompt += (
            f"PARTIE {numero_chunk}/{len(chunks)} "
            "DU DOCUMENT À STRUCTURER :\n\n"
            "Extrais exclusivement les sections, sous-sections "
            "et clauses présentes dans la partie à structurer ci-dessous. "
            "Le contexte précédent sert uniquement à comprendre "
            "la continuité des sections. "
            "Ne reproduis aucune clause provenant du contexte précédent. "
            "Respecte les marqueurs de pages du texte à structurer.\n\n"
            "TEXTE À STRUCTURER :\n\n"
            f"{chunk}"
        )

        resultat = llm.ask_json(prompt, StructureExtracted)

        if resultat is None:
            raise DocumentExtractionError(
                "Échec de la structuration de la CG : "
                f"le LLM n'a pas retourné une réponse JSON valide "
                f"pour la partie {numero_chunk}/{len(chunks)}."
            )

        toutes_les_sections.extend(resultat.sections)

    # Réattribuer un ordre global aux sections principales.
    for ordre, section in enumerate(toutes_les_sections):
        section.ordre = ordre

    return toutes_les_sections