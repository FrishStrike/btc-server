from fastapi import APIRouter

from app.api.v1 import notify, ws

router = APIRouter(prefix="/api/v1")

router.include_router(notify.router, tags=["notify"])
router.include_router(ws.router, tags=["websocket"])
