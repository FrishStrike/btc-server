import structlog
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import EmailStr

from app.cache.session_cache import SessionCache
from app.core.database import AsyncSessionFactory
from app.dependencies import get_session_cache
from app.repository.user_repository import UserRepository

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: str = Query(..., description="Unique user identifier"),
    email: EmailStr = Query(..., description="User email for offline notifications"),
    session_cache: SessionCache = Depends(get_session_cache),
) -> None:
    await websocket.accept()

    async with AsyncSessionFactory() as session:
        try:
            user_repository = UserRepository(session)
            await user_repository.upsert(user_id=user_id, email=email)
            await session.commit()
            logger.info("ws.upsert_ok", user_id=user_id)
        except Exception as exc:
            await session.rollback()
            logger.error("ws.upsert_failed", user_id=user_id, error=str(exc), exc_info=True)
            await websocket.close(code=1011)
            return

    session_cache.add(user_id, websocket)
    logger.info("ws.connected", user_id=user_id, email=email)

    try:
        await websocket.send_json({"event": "connected", "user_id": user_id})

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        logger.info("ws.disconnected", user_id=user_id)

    finally:
        session_cache.remove(user_id)