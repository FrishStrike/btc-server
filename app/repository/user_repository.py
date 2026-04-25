from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert

from app.models.user import User
from app.repository.base import BaseRepository


class UserRepository(BaseRepository):
    async def upsert(self, user_id: str, email: str) -> User:
        stmt = (
            insert(User)
            .values(id=user_id, email=email)
            .on_duplicate_key_update(email=email, last_seen_at=User.last_seen_at)
        )
        await self._session.execute(stmt)
        await self._session.flush()
        return await self.get_by_id(user_id)  # type: ignore[return-value]

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self._session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self) -> list[User]:
        result = await self._session.execute(select(User))
        return list(result.scalars().all())
