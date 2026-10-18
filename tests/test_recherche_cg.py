"""
Tâche 2 : retrouver la CG d'un CP (workflow.find_cg_for_cp) et la relier (workflow._lier).

Responsable : Driss · Tâche 2

Deux parties :
  1. TESTS UNITAIRES (sans Oracle) : find_cg et get_cg_of_cp / link_versions sont remplacées par de
     fausses fonctions qui respectent le contrat de document_repository.py (find_cg : que des CG du
     produit demandé, critère None ignoré, critère vide refusé comme _utlis.normaliser ; clé primaire
     (source, cible) sur RELATION_DOCUMENT). Données : celles du seed (Sanlam, Atlas Auto 2025 et
     2026, Atlas Habitation sans CG).
  2. TESTS SUR ORACLE avec les données fictives du seed (c'est le critère de la carte :
     « les 3 cas marchent sur les données fictives »). Ils sont ignorés (skip) si Oracle ou les
     données Atlas sont absents, avec un message qui dit quoi demander à Youssef.
     Lancer :  python -m src.database.init_db --reset --seed   puis   pytest tests/test_recherche_cg.py -v
"""
import json
from datetime import date

import pytest

from src.database import document_repository as repo
from src.orchestration import workflow as wf

CONN = object()


def _norm(texte):
    return " ".join(texte.replace("’", "'").split()).upper()


# =============================== 1. Tests unitaires ===============================

class Monde:
    def __init__(self):
        self.atlas_auto, self.atlas_hab, self.sanlam = 1, 2, 3
        self.versions, self.relations, self._n = {}, [], 100
        self.cg_2025 = self.ajouter(self.atlas_auto, "CG", "ATLAS-AUTO-CG", "2025", date(2025, 1, 1))
        self.cg_2026 = self.ajouter(self.atlas_auto, "CG", "ATLAS-AUTO-CG", "2026", date(2026, 1, 1))
        self.cg_sanlam = self.ajouter(self.sanlam, "CG", "Assur’Auto", None, None)
        self.cp_auto = self.ajouter(self.atlas_auto, "CP", "POL-AUTO", None, None)

    def ajouter(self, id_produit, type_doc, reference, numero, effet):
        self._n += 1
        self.versions[self._n] = {
            "id_version": self._n, "type_document": type_doc, "id_produit": id_produit,
            "reference": reference, "numero_version": numero, "date_effet": effet,
            "date_depot": date(2026, 1, 1)}
        return self._n


@pytest.fixture
def monde(monkeypatch):
    m = Monde()

    def find_cg(conn, id_produit, reference=None, numero_version=None):
        lignes = [v for v in m.versions.values()
                  if v["type_document"] == "CG" and v["id_produit"] == id_produit]
        if reference is not None:
            if not _norm(reference):
                raise ValueError("reference vide")              # comme _utlis.normaliser
            lignes = [v for v in lignes if v["reference"] and _norm(v["reference"]) == _norm(reference)]
        if numero_version is not None:
            lignes = [v for v in lignes if v["numero_version"] == numero_version]
        return sorted(lignes, key=lambda v: (v["date_effet"] is None,
                                             -(v["date_effet"] or date.min).toordinal()))

    def get_cg_of_cp(conn, id_cp):
        liees = [c for s, c in m.relations if s == id_cp]
        return liees[-1] if liees else None

    def link_versions(conn, source, cible, type_relation):
        assert type_relation == "SE_REFERE_A"
        if (source, cible) in m.relations:
            raise RuntimeError("pk_relation_document : doublon")
        m.relations.append((source, cible))

    monkeypatch.setattr(repo, "find_cg", find_cg)
    monkeypatch.setattr(repo, "get_cg_of_cp", get_cg_of_cp)
    monkeypatch.setattr(repo, "link_versions", link_versions)
    return m


def test_cas_trouvee_une_seule_version_exacte(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "ATLAS-AUTO-CG", "2026")
    assert r.cg["id_version"] == monde.cg_2026 and r.candidats == [] and r.motif is None


def test_cas_plusieurs_aucun_choix_arbitraire(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "ATLAS-AUTO-CG", None)
    assert r.cg is None and r.motif == wf.MOTIF_PLUSIEURS
    assert [c["id_version"] for c in r.candidats] == [monde.cg_2026, monde.cg_2025]


@pytest.mark.parametrize("reference,version", [
    ("INCONNUE", None), ("INCONNUE", "2026"), ("ATLAS-AUTO-CG", "2030")])
def test_cas_aucune_correspondance_avec_candidates_de_secours(monde, reference, version):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, reference, version)
    assert r.cg is None and r.motif == wf.MOTIF_AUCUNE_CORRESPONDANCE
    assert {c["id_version"] for c in r.candidats} == {monde.cg_2025, monde.cg_2026}


def test_produit_sans_cg_introuvable(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_hab, "ATLAS-HAB-CG", "2026")
    assert (r.cg, r.candidats, r.motif) == (None, [], wf.MOTIF_INTROUVABLE)


def test_une_cg_d_un_autre_produit_ne_sort_jamais_meme_avec_la_meme_reference(monde):
    monde.ajouter(monde.atlas_hab, "CG", "ATLAS-AUTO-CG", "2026", date(2026, 1, 1))
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "ATLAS-AUTO-CG", "2026")
    assert r.cg["id_version"] == monde.cg_2026                  # pas celle d'Atlas Habitation
    r = wf.find_cg_for_cp(CONN, monde.sanlam, "ATLAS-AUTO-CG", "2026")
    assert r.cg is None                                          # pas celle d'un autre assureur


def test_reference_sans_casse_ni_apostrophe_typographique(monde):
    for ref in ("assur'auto", "  ASSUR’AUTO ", "Assur’Auto"):
        assert wf.find_cg_for_cp(CONN, monde.sanlam, ref, None).cg["id_version"] == monde.cg_sanlam


def test_chaines_vides_traitees_comme_absentes(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "   ", "")     # le LLM met '' pour « absent »
    assert r.motif == wf.MOTIF_PLUSIEURS                         # aucun critère, 2 CG : on demande


def test_version_citee_mais_cg_sans_version_en_base_pas_de_rattachement(monde):
    r = wf.find_cg_for_cp(CONN, monde.sanlam, "Assur’Auto", "2026")
    assert r.cg is None and [c["id_version"] for c in r.candidats] == [monde.cg_sanlam]


def test_aucun_critere_cg_unique_retenue_cg_multiples_on_demande(monde):
    assert wf.find_cg_for_cp(CONN, monde.sanlam).cg["id_version"] == monde.cg_sanlam
    assert wf.find_cg_for_cp(CONN, monde.atlas_auto).motif == wf.MOTIF_PLUSIEURS


def test_candidates_pretes_pour_le_json(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "ATLAS-AUTO-CG")
    json.dumps([wf._candidat(c) for c in r.candidats])           # dates en texte


def test_refus_cg_d_un_autre_assureur_ou_produit(monde):
    with pytest.raises(wf.CGIncoherente):
        wf._exiger_meme_produit(monde.atlas_auto, monde.atlas_hab)
    with pytest.raises(wf.CGIncoherente):
        wf._exiger_meme_produit(monde.sanlam, monde.atlas_auto)
    wf._exiger_meme_produit(monde.atlas_auto, monde.atlas_auto)  # même produit : accepté


def test_refus_si_les_references_se_contredisent(monde):
    with pytest.raises(wf.CGIncoherente):
        wf._exiger_meme_reference("ATLAS-AUTO-CG", "AUTRE")
    wf._exiger_meme_reference("atlas-auto-cg", "ATLAS-AUTO-CG")
    wf._exiger_meme_reference(None, "AUTRE")                     # rien à comparer : accepté


def test_lien_se_refere_a_cree_une_fois(monde):
    wf._lier(CONN, monde.cp_auto, monde.cg_2026)
    wf._lier(CONN, monde.cp_auto, monde.cg_2026)                 # idempotent : pas de doublon
    assert monde.relations == [(monde.cp_auto, monde.cg_2026)]


def test_cp_deja_lie_a_une_autre_cg_refus_explicite(monde):
    wf._lier(CONN, monde.cp_auto, monde.cg_2025)
    with pytest.raises(wf.CGDejaLiee):
        wf._lier(CONN, monde.cp_auto, monde.cg_2026)
    assert monde.relations == [(monde.cp_auto, monde.cg_2025)]


def test_recherche_puis_lien(monde):
    r = wf.find_cg_for_cp(CONN, monde.atlas_auto, "atlas-auto-cg", "2025")
    wf._lier(CONN, monde.cp_auto, r.cg["id_version"])
    assert monde.relations == [(monde.cp_auto, monde.cg_2025)]


# =============================== 2. Tests sur Oracle (seed) ===============================

@pytest.fixture
def conn():
    oracledb = pytest.importorskip("oracledb")
    from config.settings import settings
    try:
        c = oracledb.connect(user=settings.oracle_user, password=settings.oracle_password,
                             dsn=settings.oracle_dsn)
    except Exception as exc:
        pytest.skip(f"Oracle indisponible : {exc}")
    yield c
    c.rollback()
    c.close()


def _produit(conn, assureur, produit):
    from src.database.assureur_repository import get_or_create_assureur
    from src.database.produit_repository import get_or_create_produit
    return get_or_create_produit(conn, get_or_create_assureur(conn, assureur), produit)


def _exiger_seed(conn, id_produit, minimum, quoi):
    if len(repo.find_cg(conn, id_produit)) < minimum:
        pytest.skip(f"seed insuffisant : {quoi} (à demander à Youssef, Tâche 4)")


def test_oracle_cas_1_trouvee(conn):
    p = _produit(conn, "Atlas Assurances", "Atlas Auto")
    _exiger_seed(conn, p, 2, "Atlas Auto doit avoir 2 versions de CG (2025 et 2026)")
    r = wf.find_cg_for_cp(conn, p, "ATLAS-AUTO-CG", "2026")
    assert r.cg is not None and r.cg["numero_version"] == "2026"


def test_oracle_cas_2_plusieurs(conn):
    p = _produit(conn, "Atlas Assurances", "Atlas Auto")
    _exiger_seed(conn, p, 2, "Atlas Auto doit avoir 2 versions de CG (2025 et 2026)")
    r = wf.find_cg_for_cp(conn, p, "ATLAS-AUTO-CG", None)
    assert r.cg is None and r.motif == wf.MOTIF_PLUSIEURS
    assert {"2025", "2026"} <= {c["numero_version"] for c in r.candidats}


def test_oracle_cas_3_aucune_correspondance_avec_candidates(conn):
    p = _produit(conn, "Atlas Assurances", "Atlas Auto")
    _exiger_seed(conn, p, 1, "Atlas Auto doit avoir au moins une CG")
    r = wf.find_cg_for_cp(conn, p, "REFERENCE-INCONNUE", "2026")
    assert r.cg is None and r.motif == wf.MOTIF_AUCUNE_CORRESPONDANCE and r.candidats


def test_oracle_cas_3_produit_sans_cg(conn):
    p = _produit(conn, "Atlas Assurances", "Atlas Habitation")
    if repo.find_cg(conn, p):
        pytest.skip("Atlas Habitation a déjà une CG dans ce seed")
    r = wf.find_cg_for_cp(conn, p, "ATLAS-HAB-CG", "2026")
    assert (r.cg, r.candidats, r.motif) == (None, [], wf.MOTIF_INTROUVABLE)


def test_oracle_sanlam_reference_avec_apostrophe_droite(conn):
    p = _produit(conn, "Sanlam Maroc", "Assur’Auto")
    _exiger_seed(conn, p, 1, "la CG Sanlam du seed")
    r = wf.find_cg_for_cp(conn, p, "Assur'Auto", None)
    assert r.cg is not None