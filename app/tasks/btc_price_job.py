import structlog

from app.cache.session_cache import SessionCache
from app.core.database import AsyncSessionFactory
from app.repository.price_repository import PriceRepository
from app.repository.user_repository import UserRepository
from app.service.email_service import EmailService
from app.service.price_service import PriceService

logger = structlog.get_logger(__name__)


async def btc_price_job(
    session_cache: SessionCache,
    email_service: EmailService,
) -> None:
    """
    Scheduled task: fetch BTC price, persist it, notify connected users,
    and send email alerts if threshold is crossed for offline users.
    """
    async with AsyncSessionFactory() as session:
        try:
            price_service = PriceService(
                price_repository=PriceRepository(session),
                user_repository=UserRepository(session),
                session_cache=session_cache,
                email_service=email_service,
            )
            await price_service.fetch_and_process()
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("btc_price_job.failed")
