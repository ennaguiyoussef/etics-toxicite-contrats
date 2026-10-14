"""ANALYSE_TOXICITE + EVALUER : INSERT uniquement.
Responsable : Youssef · Tâche 5
"""
import oracledb

CODES = ("T01", "T02", "T03", "T04", "T05", "T06")
JUSTIFICATION_MAX = 1000


def _valider(evaluations: dict) -> dict:
    if set(evaluations) != set(CODES):
        manquants = set(CODES) - set(evaluations)
        en_trop = set(evaluations) - set(CODES)
        raise ValueError(f"il faut exactement T01..T06 (manquants : {sorted(manquants)}, en trop : {sorted(en_trop)})")

    propres = {}
    for code, (resultat, justification) in evaluations.items():
        resultat = resultat.strip().upper()
        if resultat not in ("OUI", "NON"):
            raise ValueError(f"{code} : résultat '{resultat}' (attendu OUI ou NON)")
        justification = justification.strip() if justification else None
        if resultat == "OUI" and not justification:
            raise ValueError(f"{code} : un OUI doit être justifié")
        if justification and len(justification) > JUSTIFICATION_MAX:
            raise ValueError(f"{code} : justification > {JUSTIFICATION_MAX} caractères")
        propres[code] = (resultat, justification)
    return propres


def save_analyse(conn, id_clause: int, modele: str, version_prompt: str,
                 evaluations: dict[str, tuple[str, str | None]]) -> int:
    evaluations = _valider(evaluations)                       # 1. tout vérifier AVANT d'écrire
    score = sum(1 for resultat, _ in evaluations.values() if resultat == "OUI")

    cur = conn.cursor()
    cur.execute("SELECT code, id_critere FROM CRITERE")
    id_par_code = dict(cur.fetchall())
    if set(id_par_code) != set(CODES):
        raise RuntimeError("table CRITERE incomplète : relancer init_db")

    id_var = cur.var(oracledb.NUMBER)                         # 2. l'analyse
    cur.execute(
        "INSERT INTO ANALYSE_TOXICITE (score, modele, version_prompt, id_clause) "
        "VALUES (:score, :m, :p, :c) RETURNING id_analyse INTO :id",
        score=score, m=modele, p=version_prompt, c=id_clause, id=id_var,
    )
    id_analyse = int(id_var.getvalue()[0])

    lignes = [                                                # 3. ses 6 lignes EVALUER
        (id_analyse, id_par_code[code], resultat, justification)
        for code, (resultat, justification) in sorted(evaluations.items())
    ]
    conn.cursor().executemany(
        "INSERT INTO EVALUER (id_analyse, id_critere, resultat, justification) "
        "VALUES (:1, :2, :3, :4)",
        lignes,
    )
    return id_analyse


def get_derniere_analyse(conn, id_clause: int) -> dict | None:
    cur = conn.cursor()
    cur.execute(
        "SELECT id_analyse, score, modele, version_prompt, date_analyse "
        "FROM V_DERNIERE_ANALYSE WHERE id_clause = :c",
        c=id_clause,
    )
    row = cur.fetchone()
    if row is None:
        return None
    analyse = dict(zip(("id_analyse", "score", "modele", "version_prompt", "date_analyse"), row))

    cur.execute(
        "SELECT cr.code, e.resultat, e.justification "
        "FROM EVALUER e JOIN CRITERE cr ON cr.id_critere = e.id_critere "
        "WHERE e.id_analyse = :a ORDER BY cr.code",
        a=analyse["id_analyse"],
    )
    analyse["evaluations"] = {
        code: {"resultat": resultat, "justification": justification}
        for code, resultat, justification in cur.fetchall()
    }
    return analyse