from pydantic import BaseModel


class InsightsResponse(BaseModel):
    summary: str
    avg_polarity: float
    dominant_emotion: str
    trend: str
    insights: list[str]
    suggestions: list[str]
