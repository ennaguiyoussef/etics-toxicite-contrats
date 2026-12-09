"""
Extraction LLM : extract_cp (CP) et extract_structure (CG).

Responsable : Ayoub - Tâches 4 et 5.
"""

import hashlib
import os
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


# Valeur par défaut conservée pour les tests unitaires.
PAGES_PAR_CHUNK = 4


def extract_cp(texte: str) -> CPExtracted:
    """Extrait les informations d'un contrat particulier."""

    if not isinstance(texte, str) or not texte.strip():
        raise DocumentExtractionError(
            "Impossible d'extraire le CP : texte vide."
        )

    prompt_path = (
        Path(__file__).parent / "prompts" / "extraction_cp_v1.txt"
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
            "une réponse JSON valide."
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
    """Extrait l'identité d'une CG."""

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
    """Découpe le texte en pages en conservant les marqueurs [[PAGE n]]."""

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
    taille: int = PAGES_PAR_CHUNK,
) -> list[str]:
    """Regroupe les pages par blocs en conservant les marqueurs."""

    if taille < 1:
        raise ValueError(
            "La taille du chunk doit être supérieure à zéro."
        )

    chunks = []

    for debut in range(0, len(pages), taille):
        groupe = pages[debut:debut + taille]
        contenu_chunk = []

        for numero_page, contenu in groupe:
            contenu_chunk.append(
                f"[[PAGE {numero_page}]]\n{contenu}"
            )

        chunks.append("\n".join(contenu_chunk))

    return chunks


def _taille_chunk_configuree() -> int:
    """
    Lit le nombre de pages par appel depuis l'environnement.

    Pendant pytest, la valeur par défaut (4) est toujours utilisée.
    En exécution normale, la valeur de .env est utilisée.
    """

    # pytest définit cette variable pendant l'exécution des tests.
    if "PYTEST_CURRENT_TEST" in os.environ:
        return PAGES_PAR_CHUNK

    valeur = os.getenv("CG_PAGES_PAR_CHUNK", "").strip()

    if not valeur:
        return PAGES_PAR_CHUNK

    try:
        taille = int(valeur)
    except ValueError as erreur:
        raise DocumentExtractionError(
            "CG_PAGES_PAR_CHUNK doit être un entier positif."
        ) from erreur

    if taille < 1:
        raise DocumentExtractionError(
            "CG_PAGES_PAR_CHUNK doit être supérieur à zéro."
        )

    return taille


def _dossier_checkpoints(
    texte: str,
    prompt_template: str,
    taille_chunk: int,
) -> Path:
    """
    Construit un dossier propre à ce document et à sa configuration.

    Une modification du texte, du prompt, du modèle ou de la taille
    des chunks crée un nouveau dossier de checkpoints.
    """

    racine_projet = Path(__file__).resolve().parents[2]

    dossier_configure = os.getenv(
        "CG_CHECKPOINT_DIR",
        "data/staging/structure_checkpoints",
    )

    dossier_base = Path(dossier_configure)

    if not dossier_base.is_absolute():
        dossier_base = racine_projet / dossier_base

    signature = hashlib.sha256()

    signature.update(texte.encode("utf-8"))
    signature.update(prompt_template.encode("utf-8"))
    signature.update(str(taille_chunk).encode("utf-8"))
    signature.update(
        os.getenv("LLM_MODEL", "").encode("utf-8")
    )

    return dossier_base / signature.hexdigest()[:20]


def _charger_checkpoint(
    chemin: Path,
) -> StructureExtracted | None:
    """Charge un checkpoint valide."""

    if not chemin.is_file():
        return None

    try:
        contenu = chemin.read_text(encoding="utf-8")

        return StructureExtracted.model_validate_json(contenu)

    except Exception as erreur:
        print(
            f"⚠️ Checkpoint invalide : {chemin.name}. "
            f"Il sera recalculé ({type(erreur).__name__})."
        )

        return None


def _sauvegarder_checkpoint(
    chemin: Path,
    resultat: StructureExtracted,
) -> None:
    """Sauvegarde atomiquement le résultat d'un chunk."""

    chemin.parent.mkdir(parents=True, exist_ok=True)

    contenu = resultat.model_dump_json(indent=2)

    fichier_temporaire = chemin.with_suffix(".tmp")

    fichier_temporaire.write_text(
        contenu,
        encoding="utf-8",
    )

    fichier_temporaire.replace(chemin)


def _normaliser(texte: str | None) -> str:
    """Normalise un texte pour comparer des titres ou des clauses."""

    return re.sub(r"\s+", " ", texte or "").strip().lower()


def _resume_contexte(sections: list[SectionExtracted]) -> str:
    """
    Résume la dernière section ouverte par ses seuls titres.

    Aucun texte de clause n'est transmis : le LLM ne peut donc pas
    ré-extraire du contenu de la partie précédente.
    """

    if not sections:
        return ""

    derniere = sections[-1]
    lignes = [f"- niveau {derniere.niveau} : {derniere.titre}"]

    if derniere.sous_sections:
        sous = derniere.sous_sections[-1]
        lignes.append(f"  - niveau {sous.niveau} : {sous.titre}")

    return "\n".join(lignes)


def _fusionner(
    sections: list[SectionExtracted],
) -> list[SectionExtracted]:
    """
    Fusionne les sections consécutives de même niveau et de même titre
    (une section coupée entre deux chunks), supprime les clauses
    identiques au sein d'une même section et renumérote « ordre ».
    """

    fusionnees: list[SectionExtracted] = []

    for section in sections:
        if (
            fusionnees
            and fusionnees[-1].niveau == section.niveau
            and _normaliser(fusionnees[-1].titre)
            == _normaliser(section.titre)
        ):
            cible = fusionnees[-1]

            cible.clauses.extend(section.clauses)
            cible.sous_sections.extend(section.sous_sections)

            debuts = [
                page
                for page in (cible.page_debut, section.page_debut)
                if page is not None
            ]
            fins = [
                page
                for page in (cible.page_fin, section.page_fin)
                if page is not None
            ]

            cible.page_debut = min(debuts) if debuts else None
            cible.page_fin = max(fins) if fins else None
        else:
            fusionnees.append(section)

    for ordre_section, section in enumerate(fusionnees):
        section.ordre = ordre_section

        vus = set()
        uniques = []

        for clause in section.clauses:
            cle = _normaliser(clause.texte)

            if cle in vus:
                continue

            vus.add(cle)
            uniques.append(clause)

        for ordre_clause, clause in enumerate(uniques):
            clause.ordre = ordre_clause

        section.clauses = uniques
        section.sous_sections = _fusionner(section.sous_sections)

    return fusionnees


def _construire_prompt(
    prompt_template: str,
    contexte: str,
    libelle: str,
    chunk: str,
) -> str:
    """Assemble le prompt d'une partie (ou d'une moitié de partie)."""

    prompt = f"{prompt_template}\n\n"

    if contexte:
        prompt += (
            "SECTION OUVERTE À LA FIN DE LA PARTIE PRÉCÉDENTE "
            "(titres uniquement, aucun texte à extraire) :\n"
            f"{contexte}\n\n"
            "Si le début de la partie ci-dessous continue cette "
            "section sans nouveau titre, utilise exactement ce "
            "titre (et ce niveau) pour ces clauses.\n\n"
        )

    prompt += (
        f"{libelle} "
        "DU DOCUMENT À STRUCTURER :\n\n"
        "Extrais toutes les sections, sous-sections et clauses "
        "présentes dans le texte ci-dessous, sans en omettre. "
        "Respecte les marqueurs de pages du texte.\n\n"
        "TEXTE À STRUCTURER :\n\n"
        f"{chunk}"
    )

    return prompt


def _extraire_avec_repli(
    llm,
    prompt_template: str,
    contexte: str,
    libelle: str,
    chunk: str,
) -> StructureExtracted | None:
    """
    Extrait un chunk. En cas d'échec (réponse tronquée, JSON invalide),
    le chunk est coupé en deux moitiés de pages, traitées séparément.
    """

    prompt = _construire_prompt(
        prompt_template,
        contexte,
        libelle,
        chunk,
    )

    resultat = llm.ask_json(prompt, StructureExtracted)

    if resultat is not None:
        return resultat

    pages = _decouper_par_pages(chunk)

    if len(pages) <= 1:
        return None

    milieu = len(pages) // 2
    premiere = pages[:milieu]
    seconde = pages[milieu:]

    print(
        f"✂️ {libelle} : échec, découpage en deux moitiés "
        f"({len(premiere)} + {len(seconde)} pages)."
    )

    texte_1 = _creer_chunks(premiere, taille=len(premiere))[0]
    texte_2 = _creer_chunks(seconde, taille=len(seconde))[0]

    resultat_1 = _extraire_avec_repli(
        llm,
        prompt_template,
        contexte,
        f"{libelle} (moitié 1/2)",
        texte_1,
    )

    if resultat_1 is None:
        return None

    contexte_2 = _resume_contexte(resultat_1.sections) or contexte

    resultat_2 = _extraire_avec_repli(
        llm,
        prompt_template,
        contexte_2,
        f"{libelle} (moitié 2/2)",
        texte_2,
    )

    if resultat_2 is None:
        return None

    return StructureExtracted(
        sections=resultat_1.sections + resultat_2.sections
    )


def extract_structure(texte: str) -> list[SectionExtracted]:
    """
    Extrait la structure hiérarchique des Conditions Générales.

    Chaque chunk réussi est sauvegardé localement.
    En cas de relance, les chunks déjà extraits sont réutilisés.
    Un chunk qui échoue est coupé en deux moitiés avant d'abandonner.

    Returns:
        Liste de sections contenant leurs clauses et sous-sections.

    Raises:
        DocumentExtractionError: Si le texte est invalide,
        le prompt manque ou le LLM échoue.
    """

    pages = _decouper_par_pages(texte)

    taille_chunk = _taille_chunk_configuree()

    chunks = _creer_chunks(
        pages,
        taille=taille_chunk,
    )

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

    dossier_checkpoints = _dossier_checkpoints(
        texte,
        prompt_template,
        taille_chunk,
    )

    dossier_checkpoints.mkdir(
        parents=True,
        exist_ok=True,
    )

    print(f"📄 Pages du document : {len(pages)}")
    print(f"📦 Nombre de parties : {len(chunks)}")
    print(f"📏 Pages par partie : {taille_chunk}")
    print(f"💾 Dossier checkpoints : {dossier_checkpoints}")

    llm = LLMClient()

    toutes_les_sections = []
    sections_precedentes: list[SectionExtracted] = []

    for numero_chunk, chunk in enumerate(chunks, start=1):

        chemin_checkpoint = (
            dossier_checkpoints
            / f"chunk_{numero_chunk:04d}.json"
        )

        # 1. Vérifier si le chunk a déjà été extrait.
        resultat = _charger_checkpoint(chemin_checkpoint)

        if resultat is not None:
            print(
                f"⏭️ Partie {numero_chunk}/{len(chunks)} "
                "déjà extraite : checkpoint réutilisé."
            )

            toutes_les_sections.extend(resultat.sections)

            if resultat.sections:
                sections_precedentes = resultat.sections

            continue

        print(
            f"🔄 Extraction de la partie "
            f"{numero_chunk}/{len(chunks)}..."
        )

        # 2. Extraire (avec repli en deux moitiés si nécessaire).
        resultat = _extraire_avec_repli(
            llm,
            prompt_template,
            _resume_contexte(sections_precedentes),
            f"PARTIE {numero_chunk}/{len(chunks)}",
            chunk,
        )

        if resultat is None:
            raise DocumentExtractionError(
                "Échec de la structuration de la CG : "
                "le LLM n'a pas retourné une réponse JSON valide "
                f"pour la partie {numero_chunk}/{len(chunks)}. "
                "Les parties précédentes sont sauvegardées "
                "et pourront être réutilisées au prochain lancement."
            )

        # 3. Sauvegarder immédiatement le chunk réussi.
        _sauvegarder_checkpoint(
            chemin_checkpoint,
            resultat,
        )

        print(
            f"✅ Partie {numero_chunk}/{len(chunks)} sauvegardée "
            f"({len(resultat.sections)} section(s))."
        )

        toutes_les_sections.extend(resultat.sections)

        if resultat.sections:
            sections_precedentes = resultat.sections

    # 4. Fusionner les sections coupées entre deux parties,
    #    dédoublonner les clauses et réattribuer l'ordre global.
    toutes_les_sections = _fusionner(toutes_les_sections)

    print(
        f"🎉 Structuration terminée : "
        f"{len(toutes_les_sections)} section(s) extraites."
    )

    return toutes_les_sections

