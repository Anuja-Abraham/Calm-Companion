from typing import Optional

from pydantic import BaseModel, Field


class SpiritualChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class VerseOut(BaseModel):
    id: int
    theme: str
    religion: str
    book: str
    chapter: str
    verse: str
    text: str

    model_config = {"from_attributes": True}


class SpiritualChatResponse(BaseModel):
    theme: str
    verses: dict[str, Optional[VerseOut]]
    explanation: str
    polarity: float
    primary_emotion: str
    emotions: dict[str, float]


class LectioRequest(BaseModel):
    """Pick a verse by theme (and optional tradition key: gita, bible, quran)."""

    theme: str | None = Field(default=None, description="e.g. hope, anxiety, grief; defaults to hope")
    source: str | None = Field(
        default=None,
        description="Prefer this tradition first: gita, bible, quran",
    )


class LectioResponse(BaseModel):
    theme: str
    source: str
    reference: str
    full_text: str
    words: list[str] = Field(..., description="Verse split into tokens for timed display")
