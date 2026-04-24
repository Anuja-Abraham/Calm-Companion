from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, computed_field


class WorksheetTemplateCreate(BaseModel):
    slug: str = Field(..., min_length=1, max_length=128)
    title: str = Field(..., min_length=1)
    description: str | None = None
    form_schema: dict[str, Any] = Field(..., description="JSON form structure (fields, etc.)")


class WorksheetTemplateOut(BaseModel):
    id: int
    slug: str
    title: str
    description: str | None
    form_schema: dict[str, Any]

    model_config = {"from_attributes": True}


class WorksheetSubmitRequest(BaseModel):
    template_slug: str = Field(..., min_length=1)
    answers: dict[str, Any]


class WorksheetSubmissionOut(BaseModel):
    id: str
    user_id: str
    template_id: int
    template_slug: str | None = None
    answers: dict[str, Any]
    polarity: float | None = None
    primary_emotion: str | None = None
    emotions: dict[str, float] | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def sentiment_score(self) -> float | None:
        return self.polarity


class WorksheetSuggestionOut(BaseModel):
    slug: str
    title: str
    description: str | None = None
    reason: str
    rank: int = Field(..., ge=1)


class WorksheetSubmissionUpdate(BaseModel):
    answers: dict[str, Any]
