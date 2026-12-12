"""Point d'entrée minimal pour tester /chat si le main.py est encore vide.
Si Amina a déjà développé son application, conserver son main.py et ajouter
uniquement l'import du router et app.include_router(chat_router).
"""
from fastapi import FastAPI
from src.api.chat_routes import router as chat_router

app = FastAPI(title='ETICS')
app.include_router(chat_router)
