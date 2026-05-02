from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.responses import Response

from calm_companion.core.security import create_access_token, get_current_user, hash_password, verify_password
from calm_companion.db.database import get_db
from calm_companion.models.chat_thread import ChatMessage, ChatThread
from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User
from calm_companion.models.user_memory import UserMemory
from calm_companion.schemas.auth import (
    DataSummaryOut,
    DeleteAccountRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from calm_companion.services.mailer import safe_send_login_notice, safe_send_welcome
from calm_companion.services.redis_memory import delete_chat_thread_turns, delete_spiritual_turns
from calm_companion.spiritual.db_models import SpiritualChatLog

router = APIRouter(prefix="/auth", tags=["Auth"])


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    if request.client:
        return request.client.host
    return None


@router.post("/register", response_model=TokenResponse)
def register(
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    email = payload.email.lower()
    name = payload.name.strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    user = User(name=name, email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    background_tasks.add_task(safe_send_welcome, user.email, user.name)
    token = create_access_token(user_id=user.id, email=user.email)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    email = payload.email.lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    background_tasks.add_task(
        safe_send_login_notice,
        user.email,
        user.name,
        client_ip=_client_ip(request),
    )
    token = create_access_token(user_id=user.id, email=user.email)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
def me(current: User = Depends(get_current_user)):
    return current


@router.get("/data-summary", response_model=DataSummaryOut)
def data_summary(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    uid = current.id
    journal_entries = (
        db.query(func.count(JournalEntry.id)).filter(JournalEntry.user_id == uid).scalar() or 0
    )
    chat_threads = db.query(func.count(ChatThread.id)).filter(ChatThread.user_id == uid).scalar() or 0
    chat_messages = (
        db.query(func.count(ChatMessage.id))
        .join(ChatThread, ChatMessage.thread_id == ChatThread.id)
        .filter(ChatThread.user_id == uid)
        .scalar()
        or 0
    )
    spiritual_chat_logs = (
        db.query(func.count(SpiritualChatLog.id)).filter(SpiritualChatLog.user_id == uid).scalar() or 0
    )
    saved_memories = db.query(func.count(UserMemory.id)).filter(UserMemory.user_id == uid).scalar() or 0
    return DataSummaryOut(
        user_id=uid,
        journal_entries=int(journal_entries),
        chat_threads=int(chat_threads),
        chat_messages=int(chat_messages),
        spiritual_chat_logs=int(spiritual_chat_logs),
        saved_memories=int(saved_memories),
    )


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    payload: DeleteAccountRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """
    Permanently delete the signed-in user and associated journals, chat threads/messages,
    spiritual logs, and saved memories (SQLAlchemy cascades). Clears Redis short-term
    chat/spiritual buffers when configured.
    """
    if not verify_password(payload.password, current.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect password")

    thread_ids = [r[0] for r in db.query(ChatThread.id).filter(ChatThread.user_id == current.id).all()]
    for tid in thread_ids:
        delete_chat_thread_turns(tid)
    delete_spiritual_turns(current.id)

    db.delete(current)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
