# app/core/logging.py
import logging
import sys
import structlog
from structlog.stdlib import filter_by_level

from app.core.config import get_settings


def setup_logging() -> None:
    settings = get_settings()
    log_level = logging.DEBUG if not settings.is_production else logging.INFO

    # ✅ Настройка стандартного logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            filter_by_level,  # ✅ Теперь будет работать
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer()
            if not settings.is_production
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,  # ✅ Стандартный обёрточный класс
        context_class=dict,
        # 🔑 Ключевое исправление: используем stdlib LoggerFactory
        logger_factory=structlog.stdlib.LoggerFactory(),  
        cache_logger_on_first_use=True,
    )