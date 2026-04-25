import structlog

from app.cache.session_cache import SessionCache
from app.core.config import get_settings
from app.repository.user_repository import UserRepository
from app.service.email_service import EmailService

logger = structlog.get_logger(__name__)
settings = get_settings()


class NotifyService:
    def __init__(
        self,
        user_repository: UserRepository,
        session_cache: SessionCache,
        email_service: EmailService,
    ) -> None:
        self._user_repo = user_repository
        self._cache = session_cache
        self._email = email_service

    async def push_or_email(self, user_id: str, price: float) -> bool:
        """
        Push price to active WebSocket session if present.
        Otherwise, send an email notification if user exists in DB.

        Returns True if notification was delivered via WebSocket.
        """
        websocket = self._cache.get(user_id)

        if websocket is not None:
            await websocket.send_json({"event": "price_update", "price": price})
            logger.info("notify.ws_push", user_id=user_id, price=price)
            return True

        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            logger.warning("notify.user_not_found", user_id=user_id)
            return False

        await self._email.send(
            to=user.email,
            subject="BTC price alert",
            body=(
                f"Bitcoin price has moved significantly.\n"
                f"Current price: ${price:,.2f}\n\n"
                f"Connect to the server to receive live updates."
            ),
        )
        return False

    async def notify_all_active(self, price: float) -> None:
        """Broadcast price to every active WebSocket session."""
        for user_id, websocket in list(self._cache._sessions.items()):
            try:
                await websocket.send_json({"event": "price_update", "price": price})
            except Exception:
                logger.warning("notify.broadcast_failed", user_id=user_id)
