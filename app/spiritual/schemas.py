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
