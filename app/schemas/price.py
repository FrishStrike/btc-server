from datetime import datetime

from pydantic import BaseModel


class PriceOut(BaseModel):
    id: int
    price: float
    created_at: datetime

    model_config = {"from_attributes": True}
