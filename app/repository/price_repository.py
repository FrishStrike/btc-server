from sqlalchemy import select

from app.models.price import Price
from app.repository.base import BaseRepository


class PriceRepository(BaseRepository):
    async def save(self, price: float) -> Price:
        record = Price(price=price)
        self._session.add(record)
        await self._session.flush()
        return record

    async def get_last_two(self) -> list[Price]:
        result = await self._session.execute(
            select(Price).order_by(Price.created_at.desc()).limit(2)
        )
        return list(result.scalars().all())

    async def get_latest(self) -> Price | None:
        result = await self._session.execute(
            select(Price).order_by(Price.created_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()
