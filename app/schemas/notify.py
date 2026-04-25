from pydantic import BaseModel


class NotifyResponse(BaseModel):
    user_id: str
    delivered: bool
    message: str
