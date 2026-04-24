from pydantic import BaseModel, Field


class WorksheetAIRequest(BaseModel):
    submission_id: str = Field(..., min_length=1)


class WorksheetAIResponse(BaseModel):
    submission_id: str
    template_title: str
    template_slug: str
    feedback: str
