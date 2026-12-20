import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.clients.groq_client import ask_groq
from app.routers import chatbot, ocr, gendoc, predict, dashboard
from app.core.logging_config import configure_logging
from app.core.request_logging_middleware import register_logging_middleware

configure_logging()

app = FastAPI(
    title="SMART HRM - Microservice IA",
    description="Microservice d'Intelligence Artificielle SMART HRM : Assistant RH, OCR de documents et Analyse prédictive.",
    version="1.0.0",
)

# Configuration CORS pour permettre les requêtes depuis l'espace frontend autonome
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_logging_middleware(app)

app.include_router(chatbot.router)
app.include_router(ocr.router)
app.include_router(gendoc.router)
app.include_router(predict.router)
app.include_router(dashboard.router)

# Montage du frontend autonome
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
    css_dir = os.path.join(FRONTEND_DIR, "css")
    if os.path.isdir(css_dir):
        app.mount("/css", StaticFiles(directory=css_dir), name="css")
    js_dir = os.path.join(FRONTEND_DIR, "js")
    if os.path.isdir(js_dir):
        app.mount("/js", StaticFiles(directory=js_dir), name="js")


@app.get("/")
def index():
    """Point d'entrée : redirige ou sert l'interface autonome si présente."""
    index_file = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"status": "ok", "service": "smarthrm-ia", "message": "SMART HRM IA Microservice operational"}


@app.get("/health")
def health():
    return {"status": "ok", "service": "smarthrm-ia"}


@app.get("/test-groq")
def test_groq():
    return {"response": ask_groq("Dis bonjour en une phrase.")}