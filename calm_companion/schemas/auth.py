from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    name: str | None = None
    email: str

    model_config = {"from_attributes": True}


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., min_length=1, description="Current password to confirm deletion")


class DataSummaryOut(BaseModel):
    """Approximate counts of server-stored objects for the signed-in user."""

    user_id: str
    journal_entries: int
    chat_threads: int
    chat_messages: int
    spiritual_chat_logs: int
    saved_memories: int
