from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class OutboxEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: UUID
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


class AckResponse(BaseModel):
    status: Literal["acknowledged"] = "acknowledged"
