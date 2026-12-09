import json
import os
import time
from typing import Type, TypeVar, Optional

from pydantic import BaseModel, ValidationError
from openai import (
    OpenAI,
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    InternalServerError,
)

from config.settings import settings


T = TypeVar("T", bound=BaseModel)


class LLMEmptyResponse(Exception):
    """Le LLM a répondu sans contenu exploitable (souvent : réflexion
    qui consomme tout max_tokens)."""


class LLMTruncatedResponse(Exception):
    """La réponse a atteint max_tokens : la relancer à l'identique
    donnerait le même résultat tronqué."""


_THEMES_VALIDES = {
    "garanties",
    "exclusions",
    "resiliation",
    "franchise",
    "obligations",
    "indemnisation",
    "delai_de_carence",
    "autre",
}

# Valeurs inventées fréquemment par le LLM → thème valide le plus proche.
_THEMES_ALIAS = {
    "sanction": "obligations",
    "sanctions": "obligations",
    "decheance": "obligations",
    "déchéance": "obligations",
    "nullite": "obligations",
    "nullité": "obligations",
    "declaration": "obligations",
    "déclaration": "obligations",
    "cotisation": "obligations",
    "cotisations": "obligations",
    "obligation": "obligations",
    "prescription": "autre",
    "definition": "autre",
    "définition": "autre",
    "definitions": "autre",
    "définitions": "autre",
    "reclamation": "autre",
    "réclamation": "autre",
    "resiliations": "resiliation",
    "résiliation": "resiliation",
    "exclusion": "exclusions",
    "garantie": "garanties",
    "indemnite": "indemnisation",
    "indemnité": "indemnisation",
    "franchises": "franchise",
    "carence": "delai_de_carence",
}


def _extraire_json(contenu: str) -> str:
    """Isole l'objet JSON : retire les ```json ... ``` et le texte autour."""

    contenu = contenu.strip()

    if contenu.startswith("```json"):
        contenu = contenu[7:]
    elif contenu.startswith("```"):
        contenu = contenu[3:]

    if contenu.endswith("```"):
        contenu = contenu[:-3]

    contenu = contenu.strip()

    debut = contenu.find("{")
    fin = contenu.rfind("}")

    if debut != -1 and fin > debut:
        return contenu[debut:fin + 1]

    return contenu


def _normaliser_themes(donnees):
    """
    Corrige les erreurs récurrentes du LLM avant la validation Pydantic :
    - thème hors liste → thème proche ou « autre » ;
    - clause sans « texte » (ou texte vide) → clause supprimée ;
    - référence non textuelle → convertie en texte.

    Ne modifie jamais le texte des clauses.
    """

    if isinstance(donnees, list):
        for element in donnees:
            _normaliser_themes(element)
        return donnees

    if not isinstance(donnees, dict):
        return donnees

    clauses = donnees.get("clauses")

    if isinstance(clauses, list):
        propres = []

        for clause in clauses:
            if not isinstance(clause, dict):
                continue

            texte = clause.get("texte")

            if not isinstance(texte, str) or not texte.strip():
                continue

            theme = clause.get("theme")

            if isinstance(theme, str):
                cle = theme.strip().lower()

                if cle in _THEMES_VALIDES:
                    clause["theme"] = cle
                else:
                    clause["theme"] = _THEMES_ALIAS.get(cle, "autre")
            else:
                clause["theme"] = "autre"

            reference = clause.get("reference")

            if reference is not None and not isinstance(reference, str):
                clause["reference"] = str(reference)

            propres.append(clause)

        donnees["clauses"] = propres

    for valeur in donnees.values():
        if isinstance(valeur, (dict, list)):
            _normaliser_themes(valeur)

    return donnees


def _schema_contient_clauses(schema: Type[BaseModel]) -> bool:
    """Vrai si le schéma décrit des clauses (ex. StructureExtracted)."""

    definitions = schema.model_json_schema().get("$defs", {})

    return "ClauseExtracted" in definitions


class LLMClient:
    """Client LLM avec validation JSON et gestion des erreurs temporaires."""

    MAX_TOKENS = 8192
    TENTATIVES = 3

    def __init__(self):
        self.client = OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=600.0,
            max_retries=0,
        )
        self.model = settings.llm_model
        self.max_tokens = self._max_tokens_configure()

    def _max_tokens_configure(self) -> int:
        """
        Lit LLM_MAX_TOKENS (optionnel). Valeur invalide ou absente :
        la valeur par défaut est utilisée.
        """

        valeur = os.getenv("LLM_MAX_TOKENS", "").strip()

        if not valeur:
            return self.MAX_TOKENS

        try:
            tokens = int(valeur)
        except ValueError:
            return self.MAX_TOKENS

        return tokens if tokens > 0 else self.MAX_TOKENS

    def _desactiver_reflexion(self) -> bool:
        """
        Les modèles « reasoning » (ex. Nemotron 3.5) peuvent consommer
        tout max_tokens en réflexion et renvoyer un contenu vide.

        LLM_DISABLE_THINKING = 1 / 0 force le choix ;
        par défaut (auto), activé pour les modèles nemotron.
        """

        valeur = os.getenv("LLM_DISABLE_THINKING", "auto").strip().lower()

        if valeur in ("1", "true", "oui", "yes"):
            return True

        if valeur in ("0", "false", "non", "no"):
            return False

        return "nemotron" in (self.model or "").lower()

    def ask_json(self, prompt: str, schema: Type[T]) -> Optional[T]:

        schema_json = json.dumps(
            schema.model_json_schema(),
            ensure_ascii=False,
        )

        system_instruction = (
            "Tu es un assistant IA précis. Tu réponds UNIQUEMENT avec "
            "une INSTANCE JSON (des données) conforme au schéma ci-dessous. "
            "Ne reproduis JAMAIS le schéma lui-même (pas de clés "
            "'properties', '$defs' ou 'type' décrivant le schéma). "
            "N'ajoute aucun texte avant ou après le JSON.\n\n"
            f"SCHÉMA À RESPECTER :\n{schema_json}"
        )

        extra_body = None
        if self._desactiver_reflexion():
            extra_body = {
                "chat_template_kwargs": {"enable_thinking": False}
            }

        normaliser = _schema_contient_clauses(schema)

        def call_api(current_prompt: str) -> T:

            kwargs = {}
            if extra_body:
                kwargs["extra_body"] = extra_body

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_instruction,
                    },
                    {
                        "role": "user",
                        "content": current_prompt,
                    },
                ],
                temperature=0.1,
                max_tokens=self.max_tokens,
                timeout=600.0,
                **kwargs,
            )

            choix = response.choices[0]
            content = choix.message.content

            if choix.finish_reason == "length":
                raise LLMTruncatedResponse(
                    f"max_tokens atteint ({self.max_tokens})."
                )

            if not content or not content.strip():
                raise LLMEmptyResponse(
                    "Contenu vide "
                    f"(finish_reason={choix.finish_reason}). "
                    "Le modèle a probablement utilisé tous ses tokens "
                    "en réflexion."
                )

            brut = _extraire_json(content)

            if not normaliser:
                return schema.model_validate_json(brut)

            try:
                donnees = json.loads(brut)
            except json.JSONDecodeError:
                # JSON mal formé : Pydantic produit l'erreur de validation.
                return schema.model_validate_json(brut)

            donnees = _normaliser_themes(donnees)

            return schema.model_validate(donnees)

        prompt_initial = prompt
        prompt_courant = prompt

        for tentative in range(1, self.TENTATIVES + 1):

            try:
                return call_api(prompt_courant)

            except ValidationError as erreur:

                print(
                    f"⚠️ JSON invalide (tentative {tentative}/"
                    f"{self.TENTATIVES}) : {str(erreur)[:800]}"
                )

                if tentative == self.TENTATIVES:
                    return None

                # On repart du prompt initial pour ne pas le faire grossir.
                prompt_courant = (
                    f"{prompt_initial}\n\n"
                    "CORRECTION OBLIGATOIRE : la réponse précédente "
                    "ne respectait pas le schéma.\n"
                    f"Erreurs : {str(erreur)[:1500]}\n"
                    "Retourne uniquement une instance JSON complète et "
                    "valide (des données, pas le schéma), sans explication."
                )

            except LLMTruncatedResponse as erreur:

                # Relancer à l'identique donnerait la même troncature :
                # l'appelant doit réduire la taille de l'entrée.
                print(
                    f"⚠️ Réponse tronquée : {erreur} "
                    "Inutile de relancer à l'identique."
                )
                return None

            except LLMEmptyResponse as erreur:

                print(
                    f"⚠️ Réponse vide (tentative {tentative}/"
                    f"{self.TENTATIVES}) : {erreur}"
                )

                if tentative == self.TENTATIVES:
                    return None

                time.sleep(2)

            except (
                APITimeoutError,
                APIConnectionError,
                RateLimitError,
                InternalServerError,
            ) as erreur:

                print(
                    f"⚠️ Erreur temporaire "
                    f"({tentative}/{self.TENTATIVES}) : "
                    f"{type(erreur).__name__}: {erreur}"
                )

                if tentative == self.TENTATIVES:
                    print("❌ Nombre maximal de tentatives atteint.")
                    return None

                attente = 10 * tentative
                print(f"Nouvelle tentative dans {attente} secondes...")
                time.sleep(attente)

            except Exception as erreur:

                print(
                    f"❌ Erreur LLM : "
                    f"{type(erreur).__name__}: {erreur}"
                )
                return None

        return None