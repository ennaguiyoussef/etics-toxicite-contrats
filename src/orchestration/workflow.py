"""
Le parcours : process_cp, attach_cg, process_cg, generate_report (+ choose_cg).

Responsable : Driss · Tâches 1 et 2 (board Trello)

Ce fichier ORCHESTRE : il appelle les autres modules dans l'ordre du diagramme
de séquence (docs/architecture/architecture.html, §2). Il ne contient la logique
d'aucun d'eux : pas de SQL, pas de prompt, pas de calcul de score.

Les 3 cas de la CG (architecture.html, §2)
    (a) CG trouvée et analyse réutilisable  -> REUTILISABLE : aucun appel LLM
    (b) CG trouvée, analyse absente ou incompatible -> A_REANALYSER
    (c) CG introuvable -> statut "cg_requise" ; si le produit a des CG qui ne
        correspondent pas assez bien, on les renvoie en `candidats` (choix manuel).

Transactions (les repositories ne font jamais commit, cf. contrats_interface.md)
    Aucune connexion Oracle n'est gardée ouverte pendant un appel LLM (lent) :
    1. lecture courte (document déjà vu ?)  -> connexion fermée
    2. appels LLM (type, extraction, contrôles)  -> aucune connexion
    3. écriture CP / CG / structure / lien  -> UNE transaction, validée à la sortie du
       `with get_connection()` ; une exception annule tout (rien n'est écrit)
    4. analyse des clauses (classifier.analyze_pending) -> sa propre connexion,
       donc l'étape 3 doit être validée AVANT (sinon elle ne verrait pas la CG)
    5. rapport -> nouvelle transaction

Les fonctions des autres modules sont appelées par leur module (`ingest.ingest_pdf(...)`,
pas `from ... import`), pour que les tests puissent les remplacer avec monkeypatch.
Les fonctions attendues sont listées dans docs/contrats_interface.md.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from src.database import (
    assureur_repository,
    clause_repository,
    document_repository,
    garantie_repository,
    produit_repository,
    rapport_repository,
    section_repository,
)
from src.database.connection import get_connection
from src.ingestion import ingest
from src.report import matching, scoring
from src.structuration import doc_type, extractor, privacy, validator
from src.toxicity import cache, classifier

CP, CG = "CP", "CG"

# Statuts renvoyés à l'API
STATUT_RAPPORT = "rapport"
STATUT_CG_REQUISE = "cg_requise"
STATUT_CG_ANALYSEE = "cg_analysee"          # mode corpus : une CG prête, pas de CP

# Cas de la CG (a) et (b)
CAS_REUTILISABLE = "REUTILISABLE"
CAS_A_REANALYSER = "A_REANALYSER"

# Pourquoi la CG n'a pas été rattachée (statut cg_requise)
MOTIF_INTROUVABLE = "cg_introuvable"                      # le produit n'a aucune CG en base
MOTIF_PLUSIEURS = "plusieurs_candidates"                  # plusieurs CG répondent aux critères
MOTIF_AUCUNE_CORRESPONDANCE = "aucune_correspondance_fiable"   # des CG existent, aucune ne colle
MOTIF_NON_STRUCTUREE = "cg_non_structuree"                # CG en base mais sans clauses : à redéposer

# Ajoutée aux « limites » si la CG n'est pas confirmée et que scoring ne l'a pas déjà écrit
MENTION_CG_INCERTAINE = ("La version des conditions générales n'a pas pu être confirmée avec "
                         "certitude : l'analyse porte sur la CG retenue, qui peut différer de "
                         "celle de votre contrat.")

_LIBELLES_TYPE = {
    "CP": "un contrat particulier (CP)",
    "CG": "des conditions générales (CG)",
    "AVENANT": "un avenant",
    "ANNEXE": "une annexe",
    "NOTICE": "une notice",
}


# --------------------------------------------------------------------------- erreurs
class WorkflowError(Exception):
    """Base : le message est écrit pour être affiché à l'utilisateur."""


class DocumentInattendu(WorkflowError):
    """Mauvais type de document (ex. une CG déposée à la place d'un CP)."""


class DocumentRejete(WorkflowError):
    """Le document n'a pas passé les contrôles (extraction incomplète ou non conforme au PDF)."""


class CGIncoherente(WorkflowError):
    """La CG d'un autre assureur, produit ou référence que le CP : refusée."""


class CGDejaLiee(WorkflowError):
    """Le CP est déjà relié à une AUTRE CG (un rapport relie un CP à une seule CG)."""


class CGNonStructuree(WorkflowError):
    """La CG est en base mais sans clauses : il faut la déposer à nouveau."""


# --------------------------------------------------------------------------- résultats
@dataclass
class RechercheCG:
    """Résultat de find_cg_for_cp. `cg` est renseignée seulement si la CG est sûre."""
    cg: dict | None = None
    candidats: list[dict] = field(default_factory=list)
    motif: str | None = None


@dataclass
class ResultatParcours:
    statut: str                                  # "rapport" | "cg_requise" | "cg_analysee"
    id_version_cp: int | None = None
    id_version_cg: int | None = None
    id_rapport: int | None = None
    cas_cg: str | None = None                    # REUTILISABLE | A_REANALYSER
    motif: str | None = None                     # si cg_requise
    candidats: list[dict] = field(default_factory=list)   # si cg_requise : choix manuel
    attendu: dict | None = None                  # si cg_requise : ce que le CP annonce (écran 2)
    deja_traite: bool = False                    # CP déjà connu, rapport existant réutilisé

    def to_dict(self) -> dict:
        return asdict(self)


# =========================================================================== Tâche 1
# Les fonctions du parcours. Lire dans l'ordre du diagramme de séquence.

def process_cp(pdf_path: str | Path) -> ResultatParcours:
    """POST /cp : du PDF du CP jusqu'au rapport, ou jusqu'à la demande de CG."""
    # "Hash du fichier, texte page par page"
    doc = ingest.ingest_pdf(pdf_path)

    # 1. Lecture courte : ce fichier a-t-il déjà été traité ?
    with get_connection() as conn:
        connu = document_repository.find_version_by_hash(conn, doc["hash_contenu"])
        id_cg_existante, dernier = None, None
        if connu is not None:
            _exiger_type(connu["type_document"], CP)
            id_cg_existante = document_repository.get_cg_of_cp(conn, connu["id_version"])
            if id_cg_existante is not None:
                dernier = rapport_repository.get_dernier_rapport(conn, connu["id_version"])

    if id_cg_existante is not None:                              # fichier déjà vu : pas retraité
        id_cp = connu["id_version"]
        if dernier is not None and dernier["id_version_cg"] == id_cg_existante:
            return ResultatParcours(STATUT_RAPPORT, id_cp, id_cg_existante,
                                    dernier["id_rapport"], deja_traite=True)
        # CG liée mais pas de rapport (analyse interrompue) : on reprend, par prudence « incertaine »
        return _finaliser(id_cp, id_cg_existante, cg_incertaine=True)

    # 2. Hors connexion (LLM) : "Extraire assureur, produit, réf. et version des CG, garanties,
    #    options" puis "JSON validé (Pydantic + contrôles factuels)"
    cp = _extraire_cp(doc["texte"])

    # 3. Une seule transaction : "INSERT DOCUMENT CP, VERSION, GARANTIE" puis recherche de la CG
    with get_connection() as conn:
        if connu is None:
            id_cp, id_produit = _enregistrer_cp(conn, cp, doc["hash_contenu"])
        else:                                    # CP connu mais sans CG : on relance la recherche
            id_cp, id_produit = connu["id_version"], connu["id_produit"]

        # "Chercher la CG (assureur, produit, référence, version)"
        recherche = find_cg_for_cp(conn, id_produit, cp["reference_cg"], cp["version_cg"])
        if recherche.cg is None:
            # "Demande le dépôt de la CG" (+ liste de choix manuel si des candidates existent)
            return ResultatParcours(
                STATUT_CG_REQUISE, id_cp, motif=recherche.motif,
                candidats=[_candidat(c) for c in recherche.candidats], attendu=_attendu(cp))
        id_cg = recherche.cg["id_version"]
        if not clause_repository.list_clauses(conn, id_cg):
            # CG en base sans clauses : on ne la relie pas, il faut la redéposer
            return ResultatParcours(STATUT_CG_REQUISE, id_cp, motif=MOTIF_NON_STRUCTUREE,
                                    attendu=_attendu(cp))
        _lier(conn, id_cp, id_cg)                                # RELATION_DOCUMENT SE_REFERE_A
        incertaine = not _confirmee(recherche.cg, cp["reference_cg"], cp["version_cg"])

    return _finaliser(id_cp, id_cg, cg_incertaine=incertaine)


def attach_cg(id_version_cp: int, pdf_path: str | Path, *,
              reference_attendue: str | None = None,
              version_attendue: str | None = None) -> ResultatParcours:
    """POST /cp/{id}/cg : l'utilisateur dépose la CG demandée.

    `reference_attendue` / `version_attendue` : ce que le CP annonçait (champ `attendu`
    de la réponse cg_requise). Facultatifs : sans eux, assureur et produit sont quand même
    vérifiés, mais la référence ne l'est pas et le rapport signale une CG non confirmée.
    """
    # "Hash du fichier, texte page par page"
    doc = ingest.ingest_pdf(pdf_path)

    # "Vérifier assureur, produit, référence" ; si la CG est nouvelle : "Classer le document,
    # extraire SECTION puis CLAUSE" puis "INSERT VERSION, SECTION, CLAUSE" ; puis le lien
    id_cg = _traiter_cg(doc, id_version_cp=id_version_cp, reference_attendue=reference_attendue)

    with get_connection() as conn:
        cg = document_repository.get_version(conn, id_cg)
    incertaine = not _confirmee(cg, reference_attendue, version_attendue)
    return _finaliser(id_version_cp, id_cg, cg_incertaine=incertaine)


def choose_cg(id_version_cp: int, id_version_cg: int) -> ResultatParcours:
    """Choix manuel : l'utilisateur retient une des `candidats` au lieu de déposer un PDF.

    (Fonction en plus des 4 de la Tâche 1 : sans elle, la liste de choix manuel de la
    Tâche 2 ne mène nulle part. À valider avec Amina pour la route d'API.)
    """
    with get_connection() as conn:
        cp = _charger_version(conn, id_version_cp, CP)
        cg = _charger_version(conn, id_version_cg, CG)
        _exiger_meme_produit(cp["id_produit"], cg["id_produit"])
        if not clause_repository.list_clauses(conn, id_version_cg):
            raise CGNonStructuree("Cette CG n'a pas de clauses en base : déposez-la à nouveau.")
        _lier(conn, id_version_cp, id_version_cg)

    return _finaliser(id_version_cp, id_version_cg, cg_incertaine=True)   # choix à la main


def process_cg(pdf_path: str | Path, *, identite: dict | None = None) -> ResultatParcours:
    """Mode corpus (watcher) : une CG sans CP -> structurée et analysée, pas de rapport.

    `identite` = {"assureur", "produit", "reference", "numero_version"} tiré de
    docs/corpus.md. Si absent, il est lu dans le PDF (extractor.extract_cg_identity).
    """
    doc = ingest.ingest_pdf(pdf_path)
    id_cg = _traiter_cg(doc, identite=identite)
    cas = _preparer_analyse_cg(id_cg)
    return ResultatParcours(STATUT_CG_ANALYSEE, id_version_cg=id_cg, cas_cg=cas)


def generate_report(id_version_cp: int, *, cg_incertaine: bool = True) -> int:
    """Rapport d'un CP dont la CG est liée et analysée. Renvoie id_rapport.

    `cg_incertaine` : la version ou la référence de la CG n'est pas confirmée par le CP
    (-> scoring l'écrit dans « limites »). Vrai par défaut : on préfère trop prévenir.
    """
    with get_connection() as conn:
        id_cg = document_repository.get_cg_of_cp(conn, id_version_cp)
        if id_cg is None:
            raise WorkflowError("Ce contrat n'est relié à aucune CG : déposez-la d'abord.")

        # "Rapprocher garanties du CP et clauses de la CG (SELECTIONNER)"
        selections = matching.select_clauses(conn, id_version_cp, id_cg)
        # "Score par clause, niveau de risque, limites" puis "Rédiger la synthèse en langage simple"
        rapport = scoring.build_report(conn, id_version_cp, id_cg, selections,
                                       cg_incertaine=cg_incertaine)
        # Garde-fou : une CG incertaine doit apparaître dans les limites, même si scoring l'oublie
        limites = _avec_mention_incertaine(rapport["limites"], cg_incertaine)
        # "INSERT RAPPORT"
        return rapport_repository.create_rapport(
            conn, id_version_cp, id_cg,
            rapport["niveau_risque"], rapport["synthese"], limites, selections,
        )


# =========================================================================== Tâche 2
# Retrouver la bonne version de CG, ou dire clairement qu'elle manque.

def find_cg_for_cp(conn, id_produit: int, reference: str | None = None,
                   numero_version: str | None = None) -> RechercheCG:
    """Cherche la CG d'un CP dans Oracle (assureur + produit via id_produit, référence, version).

    La requête SQL reste dans document_repository.find_cg : ici on décide seulement quoi faire
    du résultat. find_cg ne renvoie que des CG (type 'CG') du produit demandé ; un critère à
    None est ignoré, un critère renseigné doit correspondre exactement.

    - exactement une CG répond            -> trouvée (`cg` renseignée)
    - plusieurs répondent                 -> `plusieurs_candidates`, choix manuel
    - aucune ne répond, mais le produit a d'autres CG -> `aucune_correspondance_fiable`,
      on les propose (jamais de rattachement silencieux à une CG qui ne colle pas)
    - le produit n'a aucune CG            -> `cg_introuvable`, l'utilisateur dépose la CG

    Une CG d'un autre assureur ou produit ne sort jamais d'ici : find_cg filtre sur
    id_produit. Si le CP ne cite ni référence ni version, on ne devine pas parmi plusieurs
    CG (un rapport faux est pire que pas de rapport, décision 4) ; si le produit n'en a
    qu'une, elle est retenue, et le rapport la signalera comme « non confirmée ».
    """
    reference, numero_version = _vide_en_none(reference), _vide_en_none(numero_version)

    exactes = document_repository.find_cg(conn, id_produit, reference, numero_version)
    if len(exactes) == 1:
        return RechercheCG(cg=exactes[0])
    if len(exactes) > 1:
        return RechercheCG(candidats=exactes, motif=MOTIF_PLUSIEURS)

    if reference is None and numero_version is None:       # aucun critère : déjà tout vu
        return RechercheCG(motif=MOTIF_INTROUVABLE)
    autres = document_repository.find_cg(conn, id_produit)
    if not autres:
        return RechercheCG(motif=MOTIF_INTROUVABLE)
    return RechercheCG(candidats=autres, motif=MOTIF_AUCUNE_CORRESPONDANCE)


# =========================================================================== internes
def _finaliser(id_cp: int, id_cg: int, *, cg_incertaine: bool) -> ResultatParcours:
    """Analyse de la CG si besoin (cas a ou b), puis rapport."""
    cas = _preparer_analyse_cg(id_cg)
    id_rapport = generate_report(id_cp, cg_incertaine=cg_incertaine)
    return ResultatParcours(STATUT_RAPPORT, id_cp, id_cg, id_rapport, cas_cg=cas)


def _preparer_analyse_cg(id_cg: int) -> str:
    """Cas (a) : analyses réutilisables (même hash, modèle, prompt) -> aucun appel LLM.
    Cas (b) : il manque des analyses -> analyze_pending les ajoute (INSERT, jamais UPDATE)."""
    with get_connection() as conn:
        if not clause_repository.list_clauses(conn, id_cg):
            raise CGNonStructuree("Cette CG n'a pas de clauses en base : déposez-la à nouveau.")
        reutilisable = cache.is_cg_reusable(conn, id_cg)
    if reutilisable:
        return CAS_REUTILISABLE
    # "Évaluer T01 à T06" pour chaque clause, "INSERT ANALYSE_TOXICITE et EVALUER"
    classifier.analyze_pending(id_cg)
    return CAS_A_REANALYSER


def _traiter_cg(doc: dict, *, id_version_cp: int | None = None,
                reference_attendue: str | None = None,
                identite: dict | None = None) -> int:
    """Retrouve la CG (même hash) ou l'enregistre. Renvoie id_version_cg.

    Si `id_version_cp` est donné, une CG d'un autre assureur/produit ou d'une autre référence
    est refusée, et la CG est reliée au CP dans la même transaction (exception = tout annulé).
    """
    # 1. Lecture courte
    with get_connection() as conn:
        cp = _charger_version(conn, id_version_cp, CP) if id_version_cp is not None else None
        connu = document_repository.find_version_by_hash(conn, doc["hash_contenu"])
        if connu is not None:                                    # même fichier : pas retraité
            _exiger_type(connu["type_document"], CG)
            if cp is not None:
                _exiger_meme_produit(cp["id_produit"], connu["id_produit"])
            _exiger_meme_reference(reference_attendue, connu["reference"])
            if clause_repository.list_clauses(conn, connu["id_version"]):
                if cp is not None:
                    _lier(conn, id_version_cp, connu["id_version"])
                return connu["id_version"]
            # déposée mais jamais structurée : on la structure ci-dessous, dans la même version

    # 2. Hors connexion (LLM)
    if connu is None:
        _exiger_type(_detecter_type(doc["texte"]), CG)           # "Classer le document"
        identite = _identite_cg(identite, doc["texte"])
    sections = _extraire_structure(doc["texte"])                 # "extraire SECTION puis CLAUSE"

    # 3. Une seule transaction : INSERT VERSION, SECTION, CLAUSE, lien
    with get_connection() as conn:
        if connu is None:
            id_assureur = assureur_repository.get_or_create_assureur(conn, identite["assureur"])
            id_produit = produit_repository.get_or_create_produit(
                conn, id_assureur, identite["produit"])
            if cp is not None:
                _exiger_meme_produit(cp["id_produit"], id_produit)
            _exiger_meme_reference(reference_attendue, identite["reference"])
            id_cg = document_repository.create_version(
                conn, id_produit, CG, doc["hash_contenu"],
                reference=identite["reference"], numero_version=identite["numero_version"])
        else:
            id_cg = connu["id_version"]
            if section_repository.list_sections(conn, id_cg):
                # des sections sans clause existent : réinsérer créerait des doublons
                raise WorkflowError("Cette CG est déjà partiellement enregistrée : "
                                    "contactez l'équipe technique avant de la redéposer.")
        _enregistrer_structure(conn, id_cg, sections)
        if cp is not None:
            _lier(conn, id_version_cp, id_cg)
    return id_cg


def _extraire_cp(texte: str) -> dict:
    """RGPD d'abord (rien de personnel ne part au LLM), puis extraction et contrôles factuels."""
    texte = privacy.remove_personal_data(texte)
    _exiger_type(_detecter_type(texte), CP)
    cp = extractor.extract_cp(texte)
    _exiger_valide(validator.validate_cp(cp, texte))
    return _lire_cp(cp)


def _lire_cp(cp) -> dict:
    """Seul endroit qui connaît les noms de champs de CPExtracted (à valider avec Ayoub).

    L'extraction LLM renvoie souvent '' pour « absent » : on le ramène à None.
    """
    assureur, produit = _vide_en_none(cp.assureur), _vide_en_none(cp.produit)
    if assureur is None or produit is None:
        raise DocumentRejete("L'assureur ou le produit n'a pas pu être lu dans ce contrat.")
    return {
        "assureur": assureur,
        "produit": produit,
        "reference_cg": _vide_en_none(cp.reference_cg),
        "version_cg": _vide_en_none(cp.version_cg),
        "garanties": [(g, "GARANTIE") for g in map(_vide_en_none, cp.garanties or []) if g]
                     + [(o, "OPTION") for o in map(_vide_en_none, cp.options or []) if o],
    }


def _enregistrer_cp(conn, cp: dict, hash_contenu: str) -> tuple[int, int]:
    id_assureur = assureur_repository.get_or_create_assureur(conn, cp["assureur"])
    id_produit = produit_repository.get_or_create_produit(conn, id_assureur, cp["produit"])
    id_cp = document_repository.create_version(conn, id_produit, CP, hash_contenu)
    for libelle, type_garantie in cp["garanties"]:
        garantie_repository.insert_garantie(conn, id_cp, libelle, type_garantie)
    return id_cp, id_produit


def _identite_cg(identite: dict | None, texte: str) -> dict:
    if identite is None:
        brut = extractor.extract_cg_identity(texte)
        _exiger_valide(validator.validate_cg_identity(brut, texte))
        identite = {"assureur": brut.assureur, "produit": brut.produit,
                    "reference": brut.reference, "numero_version": brut.numero_version}
    identite = {"reference": None, "numero_version": None, **identite}
    identite = {k: _vide_en_none(v) for k, v in identite.items()}
    if identite["assureur"] is None or identite["produit"] is None:
        raise DocumentRejete("L'assureur ou le produit n'a pas pu être lu dans cette CG.")
    return identite


def _extraire_structure(texte: str) -> list:
    sections = extractor.extract_structure(texte)
    _exiger_valide(validator.validate_structure(sections, texte))
    if _compter_clauses(sections) == 0:
        raise DocumentRejete("Aucune clause n'a pu être extraite de ce document.")
    return sections


def _compter_clauses(sections: list) -> int:
    return sum(len(s.clauses or []) + _compter_clauses(s.sous_sections or []) for s in sections)


def _enregistrer_structure(conn, id_version: int, sections: list,
                           id_parent: int | None = None) -> None:
    """Sections (avec leurs pages) puis clauses ; les sous-sections pointent vers leur parent."""
    for s in sections:
        id_section = section_repository.insert_section(
            conn, id_version, s.titre, s.niveau, s.ordre, s.page_debut, s.page_fin,
            id_section_parent=id_parent)
        for c in s.clauses or []:
            clause_repository.insert_clause(conn, id_section, c.texte, c.theme, c.ordre,
                                            reference=c.reference)
        _enregistrer_structure(conn, id_version, s.sous_sections or [], id_section)


def _detecter_type(texte: str) -> str:
    return doc_type.detect_document_type(texte)["type_document"]


def _charger_version(conn, id_version: int, type_attendu: str) -> dict:
    version = document_repository.get_version(conn, id_version)
    if version is None:
        raise WorkflowError(f"Document introuvable (version {id_version}).")
    _exiger_type(version["type_document"], type_attendu)
    return version


def _lier(conn, id_cp: int, id_cg: int) -> None:
    """CP -> CG (SE_REFERE_A). Lien identique déjà présent : rien. Autre CG déjà liée : refus.

    (Jamais de second lien silencieux : get_cg_of_cp ne renvoie qu'une CG et le rapport
    deviendrait ambigu.)
    """
    existante = document_repository.get_cg_of_cp(conn, id_cp)
    if existante == id_cg:
        return
    if existante is not None:
        raise CGDejaLiee("Ce contrat est déjà relié à une autre CG : "
                         "il ne peut pas en avoir deux.")
    document_repository.link_versions(conn, id_cp, id_cg, "SE_REFERE_A")


def _exiger_type(trouve: str, attendu: str) -> None:
    if trouve != attendu:
        raise DocumentInattendu(
            f"Ce document est {_LIBELLES_TYPE.get(trouve, trouve)} ; "
            f"{_LIBELLES_TYPE.get(attendu, attendu)} était attendu.")


def _exiger_valide(problemes: Any) -> None:
    """Les contrôles d'Ayoub lèvent une exception OU renvoient la liste des problèmes."""
    if problemes:
        raise DocumentRejete(problemes if isinstance(problemes, str)
                             else " ; ".join(map(str, problemes)))


def _exiger_meme_produit(id_produit_cp: int, id_produit_cg: int) -> None:
    if id_produit_cp != id_produit_cg:
        raise CGIncoherente(
            "Cette CG appartient à un autre assureur ou à un autre produit que votre contrat. "
            "Un rapport établi avec une mauvaise CG serait faux : elle est refusée.")


def _exiger_meme_reference(attendue: str | None, trouvee: str | None) -> None:
    """Refus seulement si les deux références sont connues ET différentes."""
    attendue, trouvee = _vide_en_none(attendue), _vide_en_none(trouvee)
    if attendue is not None and trouvee is not None and _cle(attendue) != _cle(trouvee):
        raise CGIncoherente(
            f"Cette CG porte la référence « {trouvee} » alors que votre contrat cite « {attendue} ».")


def _confirmee(cg: dict, reference: str | None, version: str | None) -> bool:
    """Vrai seulement si le CP cite référence ET version et que la CG les porte."""
    reference, version = _vide_en_none(reference), _vide_en_none(version)
    return (reference is not None and version is not None
            and _cle(cg.get("reference")) == _cle(reference)
            and _cle(cg.get("numero_version")) == _cle(version))


def _avec_mention_incertaine(limites: Any, cg_incertaine: bool) -> Any:
    """Ajoute la mention « CG incertaine » aux limites (texte ou liste) si elle n'y est pas déjà."""
    if not cg_incertaine:
        return limites
    if isinstance(limites, (list, tuple)):
        deja = any("incertain" in str(x).lower() for x in limites)
        return list(limites) if deja else [*limites, MENTION_CG_INCERTAINE]
    texte = str(limites).strip() if limites else ""
    if "incertain" in texte.lower():
        return texte
    return f"{texte}\n- {MENTION_CG_INCERTAINE}" if texte else MENTION_CG_INCERTAINE


def _vide_en_none(valeur: Any) -> str | None:
    """'  ATLAS-AUTO-CG ' -> 'ATLAS-AUTO-CG' ; '' ou None -> None (le LLM met '' pour « absent »)."""
    if valeur is None:
        return None
    texte = " ".join(str(valeur).split())
    return texte or None


def _cle(texte: str | None) -> str | None:
    """Comparaison tolérante : espaces, apostrophes typographiques, casse."""
    if texte is None:
        return None
    return " ".join(texte.replace("’", "'").replace("‘", "'").split()).casefold()


def _iso(valeur: Any) -> Any:
    return valeur.isoformat() if isinstance(valeur, (date, datetime)) else valeur


def _candidat(cg: dict) -> dict:
    """Une candidate pour l'écran « demande de la CG » (dates en texte : JSON direct)."""
    return {k: _iso(cg.get(k)) for k in ("id_version", "reference", "numero_version",
                                         "date_effet", "date_depot")}


def _attendu(cp: dict) -> dict:
    return {k: cp[k] for k in ("assureur", "produit", "reference_cg", "version_cg")}