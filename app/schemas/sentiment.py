from pydantic import BaseModel, Field


class SentimentSourceOut(BaseModel):
    kind: str
    ref_id: str | None = None
    polarity: float
    primary_emotion: str
    weight: float
    note: str


class WellnessProfileResponse(BaseModel):
    """Blended view of journal + worksheets + spiritual chat for the signed-in user."""

    blended_polarity: float
    blended_primary_emotion: str
    blended_emotions: dict[str, float]
    sources: list[SentimentSourceOut]


class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1)


class SentimentResponse(BaseModel):
    polarity: float
    primary: str
    emotions: dict[str, float]
