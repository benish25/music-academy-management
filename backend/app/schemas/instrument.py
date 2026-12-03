from datetime import datetime
from pydantic import BaseModel


class InstrumentResponse(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
