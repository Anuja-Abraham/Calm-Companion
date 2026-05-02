"""Short-term chat: threads + recent messages."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from calm_companion.models.chat_thread import ChatMessage, ChatThread
from calm_companion.models.user import User


def ensure_thread(
    db: Session,
    user: User,
    *,
    thread_id: str | None,
    new_thread: bool,
) -> ChatThread:
    if thread_id:
        t = (
            db.query(ChatThread)
            .filter(ChatThread.id == thread_id, ChatThread.user_id == user.id)
            .first()
        )
        if not t:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat thread not found")
        return t

    if new_thread:
        t = ChatThread(id=str(uuid.uuid4()), user_id=user.id, title=None)
        db.add(t)
        db.commit()
        db.refresh(t)
        return t

    t = (
        db.query(ChatThread)
        .filter(ChatThread.user_id == user.id)
        .order_by(desc(ChatThread.updated_at))
        .first()
    )
    if t:
        return t

    t = ChatThread(id=str(uuid.uuid4()), user_id=user.id, title=None)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def touch_thread(db: Session, thread: ChatThread) -> None:
    thread.updated_at = datetime.now(timezone.utc)
    db.add(thread)


def load_recent_messages(db: Session, thread_id: str, *, limit: int = 24) -> list[ChatMessage]:
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.thread_id == thread_id)
        .order_by(desc(ChatMessage.created_at))
        .limit(limit)
        .all()
    )[::-1]


def format_short_term_block(messages: list[ChatMessage]) -> str:
    if not messages:
        return ""
    lines: list[str] = []
    for m in messages:
        who = "User" if m.role == "user" else "Assistant"
        body = (m.content or "").replace("\n", " ").strip()
        if len(body) > 600:
            body = body[:599] + "…"
        lines.append(f"{who}: {body}")
    return "\n\nRecent conversation in this thread (short-term memory):\n" + "\n".join(lines)


def append_message(db: Session, thread_id: str, role: str, content: str) -> ChatMessage:
    msg = ChatMessage(
        id=str(uuid.uuid4()),
        thread_id=thread_id,
        role=role,
        content=content,
    )
    db.add(msg)
    return msg
