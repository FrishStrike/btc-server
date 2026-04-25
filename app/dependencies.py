from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.session_cache import SessionCache
from app.core.database import get_db
from app.repository.price_repository import PriceRepository
from app.repository.user_repository import UserRepository
from app.service.email_service import EmailService
from app.service.price_service import PriceService

# Singleton instances shared across the application lifetime
_session_cache = SessionCache()
_email_service = EmailService()


def get_session_cache() -> SessionCache:
    return _session_cache


def get_email_service() -> EmailService:
    return _email_service


def get_price_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> PriceRepository:
    return PriceRepository(session)


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserRepository:
    return UserRepository(session)


def get_price_service(
    price_repository: Annotated[PriceRepository, Depends(get_price_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    session_cache: Annotated[SessionCache, Depends(get_session_cache)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> PriceService:
    return PriceService(
        price_repository=price_repository,
        user_repository=user_repository,
        session_cache=session_cache,
        email_service=email_service,
    )
