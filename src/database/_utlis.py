"""Fonctions internes partagées par les repositories.
Responsable : Youssef · Tâche 5
"""


def normaliser(texte: str, champ: str = "valeur") -> str:
    """'  Sanlam   Maroc ' -> 'Sanlam Maroc' ; erreur si vide."""
    if texte is None:
        raise ValueError(f"{champ} manquant")
    texte = texte.replace("’", "'").replace("‘", "'")
    texte = " ".join(texte.split())
    if not texte:
        raise ValueError(f"{champ} vide")
    return texte


def sql_norm(colonne: str) -> str:
    """Expression SQL qui normalise une colonne comme normaliser() le fait en Python."""
    return f"UPPER(REPLACE({colonne}, UNISTR('\\2019'), ''''))"