"""
Middleware de logging des requêtes HTTP pour smart-hrm-ia.

Logue automatiquement chaque requête entrante (méthode, chemin, status,
durée) avec un request_id unique, sans nécessiter de modifier le code des
routers existants (chatbot.py, ocr.py, predict.py, gen-doc.py).
"""
import time

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.logging_config import get_logger, set_request_id

logger = get_logger("app.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Pour chaque requête :
    - génère un request_id unique
    - logue le début (méthode + chemin)
    - logue la fin avec status code + durée en ms
    - en cas d'exception non gérée, logue l'erreur AVANT qu'elle remonte
    """

    async def dispatch(self, request: Request, call_next):
        request_id = set_request_id()
        start = time.perf_counter()

        logger.info(f"--> {request.method} {request.url.path}")

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                f"<-- {request.method} {request.url.path} "
                f"UNHANDLED EXCEPTION after {duration_ms:.0f}ms"
            )
            raise

        duration_ms = (time.perf_counter() - start) * 1000
        log_level = logger.warning if response.status_code >= 400 else logger.info
        log_level(
            f"<-- {request.method} {request.url.path} "
            f"status={response.status_code} duration={duration_ms:.0f}ms"
        )
        response.headers["X-Request-ID"] = request_id
        return response


def register_logging_middleware(app: ASGIApp) -> None:
    """Fonction utilitaire d'enregistrement, pour garder main.py minimal."""
    app.add_middleware(RequestLoggingMiddleware)