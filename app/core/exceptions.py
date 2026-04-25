class AppError(Exception):
    """Base application error."""


class UserNotFoundError(AppError):
    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        super().__init__(f"User '{user_id}' not found.")


class NoActiveSessionError(AppError):
    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        super().__init__(f"No active WebSocket session for user '{user_id}'.")


class PriceFetchError(AppError):
    def __init__(self, reason: str) -> None:
        super().__init__(f"Failed to fetch BTC price: {reason}")
