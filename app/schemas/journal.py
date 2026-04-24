from datetime import datetime

from pydantic import BaseModel, Field, computed_field


class JournalCreateRequest(BaseModel):
    text: str = Field(..., min_length=1)


class JournalEntryOut(BaseModel):
    id: str
    user_id: str
    text: str
    created_at: datetime
    polarity: float
    primary_emotion: str
    emotions: dict[str, float]

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def sentiment_score(self) -> float:
        """Same scale as polarity (-1 negative … +1 positive); explicit alias for clients."""
        return self.polarity


class JournalStatsResponse(BaseModel):
    entry_count: int
    average_polarity: float | None
    most_common_primary_emotion: str | None
    primary_emotion_counts: dict[str, int]


class JournalCreateResponse(BaseModel):
    """Saved journal entry (crisis screening runs server-side only; not exposed here)."""

    entry: JournalEntryOut
