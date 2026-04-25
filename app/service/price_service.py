import httpx
import structlog

from app.cache.session_cache import SessionCache
from app.core.config import get_settings
from app.core.exceptions import PriceFetchError
from app.repository.price_repository import PriceRepository
from app.repository.user_repository import UserRepository
from app.service.email_service import EmailService
from app.service.notify_service import NotifyService

logger = structlog.get_logger(__name__)
settings = get_settings()

CRYPTOCOMPARE_URL = "https://min-api.cryptocompare.com/data/price"


class PriceService:
    def __init__(
        self,
        price_repository: PriceRepository,
        user_repository: UserRepository,
        session_cache: SessionCache,
        email_service: EmailService,
    ) -> None:
        self._price_repo = price_repository
        self._user_repo = user_repository
        self._cache = session_cache
        self._notify = NotifyService(user_repository, session_cache, email_service)

    async def fetch_current_price(self) -> float:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                CRYPTOCOMPARE_URL,
                params={"fsym": "BTC", "tsyms": "USD"},
                headers={"authorization": f"Apikey {settings.cryptocompare_api_key}"},
            )

        if response.status_code != 200:
            raise PriceFetchError(f"HTTP {response.status_code}")

        data = response.json()

        if "USD" not in data:
            raise PriceFetchError(f"Unexpected response: {data}")

        return float(data["USD"])

    async def fetch_and_process(self) -> None:
        try:
            current_price = await self.fetch_current_price()
        except PriceFetchError:
            logger.exception("price_service.fetch_failed")
            return

        await self._price_repo.save(current_price)
        logger.info("price_service.saved", price=current_price)

        # Always push latest price to all connected clients
        await self._notify.notify_all_active(current_price)

        # Check threshold only if we have a previous price to compare
        last_two = await self._price_repo.get_last_two()
        if len(last_two) < 2:
            return

        previous_price = float(last_two[1].price)
        delta = abs(current_price - previous_price)

        if delta < settings.btc_price_threshold:
            return

        direction = "up" if current_price > previous_price else "down"
        logger.info(
            "price_service.threshold_crossed",
            previous=previous_price,
            current=current_price,
            delta=delta,
            direction=direction,
        )

        # Email all users who are not currently connected
        all_users = await self._user_repo.get_all()
        for user in all_users:
            if not self._cache.has(user.id):
                await self._notify.push_or_email(user.id, current_price)
