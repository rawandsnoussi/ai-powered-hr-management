"""
Configuration de logging centralisée pour smart-hrm-ia.

But : avoir des logs structurés et cohérents sur les 3 endpoints IA
(chatbot, ocr, predict), pour pouvoir diagnostiquer rapidement un problème
en démo ou en recette, au lieu de deviner à partir des seuls tracebacks
uvicorn.

Usage minimal dans un fichier existant :
    from app.core.logging_config import get_logger
    logger = get_logger(__name__)
    logger.info("message", extra={"request_id": ..., "user_id": ...})
"""
import logging
import sys
import time
import uuid
from contextvars import ContextVar

_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    """Injecte le request_id courant dans chaque record de log."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _request_id_ctx.get()
        return True


def set_request_id(request_id: str | None = None) -> str:
    """Génère (ou fixe) un request_id pour la requête HTTP en cours."""
    rid = request_id or str(uuid.uuid4())[:8]
    _request_id_ctx.set(rid)
    return rid


LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | req=%(request_id)s | %(message)s"


def configure_logging(level: int = logging.INFO) -> None:
    """
    À appeler une seule fois au démarrage de l'application (dans main.py).
    Configure le logger racine avec un format structuré uniforme.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(RequestIdFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Raccourci pour obtenir un logger nommé (généralement __name__ du fichier appelant)."""
    return logging.getLogger(name)


class Timer:
    """Context manager pour mesurer la durée d'un bloc."""

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000