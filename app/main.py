from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.core.database import engine, Base
from app.core.logging import setup_logging
from app.dependencies import _email_service, _session_cache
from app.models import price, user  # noqa: F401 — register models with Base.metadata
from app.tasks.btc_price_job import btc_price_job

setup_logging()
logger = structlog.get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("app.starting", env=settings.app_env)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        btc_price_job,
        trigger="interval",
        seconds=settings.btc_fetch_interval_seconds,
        kwargs={
            "session_cache": _session_cache,
            "email_service": _email_service,
        },
        id="btc_price_job",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()
    logger.info("scheduler.started", interval_seconds=settings.btc_fetch_interval_seconds)

    yield

    scheduler.shutdown(wait=False)
    await engine.dispose()
    logger.info("app.stopped")


app = FastAPI(
    title="BTC Price Notifier",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url=None,
)

app.include_router(v1_router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}