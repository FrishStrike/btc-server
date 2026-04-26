import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from aiosmtplib.errors import SMTPException

from app.cache.session_cache import SessionCache
from app.dependencies import (
    get_price_repository,
    get_price_service,
    get_session_cache,
    get_user_repository,
)
from app.repository.price_repository import PriceRepository
from app.repository.user_repository import UserRepository
from app.schemas.notify import NotifyResponse
from app.service.notify_service import NotifyService
from app.service.email_service import EmailService
from app.dependencies import get_email_service

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/notify/{user_id}",
    response_model=NotifyResponse,
    summary="Push current BTC price to a user's active session",
)
async def notify_user(
    user_id: str,
    price_repository: PriceRepository = Depends(get_price_repository),
    user_repository: UserRepository = Depends(get_user_repository),
    session_cache: SessionCache = Depends(get_session_cache),
    email_service: EmailService = Depends(get_email_service),
) -> NotifyResponse:
    latest = await price_repository.get_latest()

    if latest is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No price data available yet.",
        )

    user = await user_repository.get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{user_id}' not found.",
        )

    notify_service = NotifyService(
        user_repository=user_repository,
        session_cache=session_cache,
        email_service=email_service,
    )

    try:
        delivered = await notify_service.push_or_email(user_id, float(latest.price))
    except SMTPException as exc:
        logger.error("notify.smtp_error", user_id=user_id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to send email — check SMTP credentials in .env.",
        )
    return NotifyResponse(
        user_id=user_id,
        delivered=delivered,
        message="Delivered via WebSocket." if delivered else "No active session — email sent.",
    )
