# SMART HRM AI

Démonstrateur de microservice IA pour les ressources humaines. Le projet
regroupe une interface web et une API FastAPI.

## Fonctionnalités

- Assistant RH avec recherche locale dans des exemples fictifs et LLM Groq.
- OCR de documents via un modèle de vision compatible OpenAI, local ou distant.
- Analyse de tendances d'absence et de turnover sur des données synthétiques.
- Maquettes de documents RH explicitement non officielles.

Les données, politiques et résultats fournis par défaut sont synthétiques. Ne
les utilisez pas pour prendre des décisions réelles ni ne transmettez de
données personnelles à ce démonstrateur.

## Lancement avec Docker

1. Copiez `.env.example` vers `.env` et renseignez vos propres paramètres.
2. Lancez `docker compose up --build`.
3. Ouvrez `http://localhost:8000` ou la documentation API sur `/docs`.

## Lancement local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Renseignez `GROQ_API_KEY` pour le chatbot et configurez `VLM_MODEL` et
`OLLAMA_URL` pour l'OCR. Les identifiants sont locaux et ne doivent jamais être
commités.

## Données et modèles

Le module prédictif génère ses propres données de démonstration et entraîne un
modèle local au premier besoin. Les données générées et les modèles sont
ignorés par Git.
