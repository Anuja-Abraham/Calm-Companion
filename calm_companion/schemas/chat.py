from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1)
    thread_id: str | None = Field(
        default=None,
        description="Continue this thread; omit to resume latest or auto-create.",
    )
    new_thread: bool = Field(
        default=False,
        description="If true (and thread_id omitted), start a fresh conversation thread.",
    )
    citation_mode: bool = Field(
        default=False,
        description="When true, the model must cite journal claims with [journal:ENTRY_ID] after quotes.",
    )


class ChatResponse(BaseModel):
    response: str
    thread_id: str


class ChatThreadOut(BaseModel):
    id: str
    user_id: str
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatMessageOut(BaseModel):
    id: str
    thread_id: str
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
