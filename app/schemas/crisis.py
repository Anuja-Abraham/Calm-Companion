from pydantic import BaseModel, Field


class CrisisRequest(BaseModel):
    text: str = Field(..., min_length=1)


class Helpline(BaseModel):
    name: str
    phone: str
    hours: str | None = None


class CrisisResponse(BaseModel):
    risk: str
    message: str
    matched_keywords: list[str]
    helplines: list[Helpline]
