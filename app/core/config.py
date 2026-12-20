from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    app_env: str = "development"
    vlm_model: str = "qwen/qwen3-vl-8b"
    ollama_url: str = "http://localhost:1234/v1"

    # Seuils de démonstration configurables via l'environnement.
    turnover_seniority_threshold_months: int = 12
    turnover_seniority_weight: float = 0.25
    turnover_sick_count_threshold: int = 3
    turnover_sick_weight: float = 0.25
    turnover_absence_days_threshold: float = 8.0
    turnover_absence_weight: float = 0.20
    turnover_at_risk_departments: str = "Sales,Engineering"
    turnover_department_weight: float = 0.10
    turnover_risk_low_max: float = 0.3
    turnover_risk_medium_max: float = 0.6
    absence_mae_threshold_days: float = 2.0

    class Config:
        env_file = ".env"

settings = Settings()