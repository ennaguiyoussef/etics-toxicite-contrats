import json
from typing import Type, TypeVar, Optional
from pydantic import BaseModel, ValidationError
from openai import OpenAI
from config.settings import settings 

# Définition d'un type générique lié à BaseModel pour le typage strict de Pydantic
T = TypeVar('T', bound=BaseModel)

class LLMClient:
    """Client pour interagir avec le modèle LLM et forcer une sortie JSON validée."""
    
    def __init__(self):
        # Initialisation du client OpenAI avec l'URL de base et la clé API depuis les paramètres
        self.client = OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key
        )
        self.model = settings.llm_model

    def ask_json(self, prompt: str, schema: Type[T]) -> Optional[T]:
        """
        Envoie un prompt au LLM et s'assure que la réponse respecte le schéma Pydantic fourni.
        """
        # Instruction système pour forcer le modèle à répondre uniquement en JSON selon le schéma
        system_instruction = (
            "Tu es un assistant IA précis. Tu dois répondre UNIQUEMENT avec un objet JSON valide "
            f"qui respecte strictement ce schéma JSON : {json.dumps(schema.model_json_schema())}. "
            "Ne réponds rien d'autre que le JSON."
        )

        def _call_api() -> T:
            # Appel à l'API. 'response_format' a été retiré car il provoque un retour 'None' sur certains modèles NVIDIA.
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 # Température basse pour des réponses déterministes et précises
            )
            
            content = response.choices[0].message.content
            
            # Vérification si l'API retourne un contenu vide
            if content is None:
                raise ValueError("L'API a retourné un contenu vide (None).")
            
            # Nettoyage du contenu au cas où le modèle inclut des balises de code Markdown (```json ... ```)
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
                
            # Validation stricte du JSON nettoyé avec le schéma Pydantic
            return schema.model_validate_json(content.strip())

        # Première tentative d'appel à l'API
        try:
            return _call_api()
        except Exception as e:
            print(f"⚠️ Échec de la 1ère tentative ({type(e).__name__} : {e}). Nouvel essai...")
            # Deuxième tentative en cas d'échec (ex: erreur de validation ou de parsing)
            try:
                return _call_api()
            except Exception as e_retry:
                print(f"❌ Échec de la 2ème tentative : {e_retry}")
                return None