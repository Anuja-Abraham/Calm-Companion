from datetime import datetime

from pydantic import BaseModel, Field


class UserMemoryOut(BaseModel):
    id: str
    user_id: str
    content: str
    source: str
    reference_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserMemoryCreate(BaseModel):
    """Optional manual long-term note (e.g. therapist-approved reminder)."""

    content: str = Field(..., min_length=1, max_length=2000)
