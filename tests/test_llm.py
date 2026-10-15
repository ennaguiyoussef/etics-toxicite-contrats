from pydantic import BaseModel
from src.llm.client import LLMClient

# Schéma Pydantic de test
class TestSchema(BaseModel):
    id: int
    message: str
    is_valid: bool

def test_ask_json_10_times():
    llm = LLMClient()
    success_count = 0

    print("🚀 Début du test des 10 appels consécutifs...")
    for i in range(1, 11):
        prompt = f"Génère une réponse avec l'id {i}, un message 'Test {i}', et is_valid à true."
        result = llm.ask_json(prompt, TestSchema)
        
        # Vérification que le résultat est correct et que l'id correspond au numéro demandé
        if result and isinstance(result, TestSchema) and result.id == i:
            print(f"✅ Appel {i}/10 réussi : {result.model_dump()}")
            success_count += 1
        else:
            # Affichage du résultat pour voir exactement ce que le modèle a retourné en cas d'échec
            print(f"❌ Appel {i}/10 échoué. Résultat obtenu : {result}")

    if success_count == 10:
        print("\n🎉 SUCCÈS : 10 appels d'affilée ont renvoyé un JSON valide !")
    else:
        print(f"\n⚠️ ÉCHEC : Seuls {success_count}/10 appels ont réussi.")

if __name__ == "__main__":
    test_ask_json_10_times()