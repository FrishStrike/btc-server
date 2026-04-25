from fastapi import WebSocket


class SessionCache:
    """In-memory registry of active WebSocket sessions keyed by user_id."""

    def __init__(self) -> None:
        self._sessions: dict[str, WebSocket] = {}

    def add(self, user_id: str, websocket: WebSocket) -> None:
        self._sessions[user_id] = websocket

    def remove(self, user_id: str) -> None:
        self._sessions.pop(user_id, None)

    def get(self, user_id: str) -> WebSocket | None:
        return self._sessions.get(user_id)

    def has(self, user_id: str) -> bool:
        return user_id in self._sessions

    def __len__(self) -> int:
        return len(self._sessions)
