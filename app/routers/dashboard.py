"""
Endpoint dashboard prédictions.

Expose une vue agrégée (turnover + absences) sur l'ensemble des employés
du dataset synthétique, en réutilisant le pipeline déjà validé dans
predict_logic.py (aucune logique de prédiction dupliquée ici).

Périmètre volontairement minimal :
pas de filtres, pas de pagination, pas de connexion à un backend externe — un
dashboard fonctionnel et démontrable, pas une V2 complète.
"""
from fastapi import APIRouter, HTTPException, status

from app.core.logging_config import get_logger
from app.services.dashboard_logic import (
    compute_absence_overview,
    compute_dashboard_summary,
    compute_turnover_overview,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
logger = get_logger(__name__)


@router.get("/predictions")
def get_dashboard_summary():
    """Vue combinée turnover + absences, pour affichage direct dans un dashboard front."""
    try:
        return compute_dashboard_summary()
    except Exception as exc:
        logger.exception("Échec du calcul du dashboard prédictions")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Impossible de calculer le dashboard : {exc}",
        ) from exc


@router.get("/predictions/turnover")
def get_turnover_overview():
    """Vue turnover seule (répartition des risques, top employés à risque, par département)."""
    try:
        return compute_turnover_overview()
    except Exception as exc:
        logger.exception("Échec du calcul de l'overview turnover")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Impossible de calculer l'overview turnover : {exc}",
        ) from exc


@router.get("/predictions/absences")
def get_absence_overview():
    """Vue absences seule (moyenne globale, moyenne par département, MAE du modèle)."""
    try:
        return compute_absence_overview()
    except Exception as exc:
        logger.exception("Échec du calcul de l'overview absences")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Impossible de calculer l'overview absences : {exc}",
        ) from exc
