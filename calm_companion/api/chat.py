from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session
from starlette.responses import Response

from calm_companion.core.gemini import generate_response
from calm_companion.core.security import get_current_user
from calm_companion.db.database import get_db
from calm_companion.models.chat_thread import ChatMessage, ChatThread
from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User
from calm_companion.schemas.chat import ChatMessageOut, ChatRequest, ChatResponse, ChatThreadOut
from calm_companion.services.chat_memory import (
    append_message,
    ensure_thread,
    format_short_term_block,
    load_recent_messages,
    touch_thread,
)
from calm_companion.services.crisis import log_crisis_if_elevated
from calm_companion.services.long_term_memory import load_memory_prompt_block
from calm_companion.services.redis_memory import append_chat_turns, format_turns_block, load_chat_turns

router = APIRouter(prefix="/chat", tags=["Chat"])

_JOURNAL_CONTEXT_LIMIT = 5
_JOURNAL_SNIP_LEN = 280
_SHORT_TERM_MESSAGE_LIMIT = 24


@router.get("/threads", response_model=list[ChatThreadOut])
def list_threads(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    rows = (
        db.query(ChatThread)
        .filter(ChatThread.user_id == current.id)
        .order_by(desc(ChatThread.updated_at))
        .limit(50)
        .all()
    )
    return rows


@router.get("/threads/{thread_id}/messages", response_model=list[ChatMessageOut])
def list_thread_messages(
    thread_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    limit: int = 80,
):
    t = db.query(ChatThread).filter(ChatThread.id == thread_id, ChatThread.user_id == current.id).first()
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    lim = min(max(limit, 1), 200)
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.created_at.asc())
        .limit(lim)
        .all()
    )
    return rows


@router.post("", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    thread = ensure_thread(
        db,
        user,
        thread_id=payload.thread_id,
        new_thread=payload.new_thread,
    )

    log_crisis_if_elevated(payload.text, context="chat", user_id=user.id)

    long_term_block = load_memory_prompt_block(db, user.id, limit=12)

    journal_block = ""
    recent = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user.id)
        .order_by(desc(JournalEntry.created_at))
        .limit(_JOURNAL_CONTEXT_LIMIT)
        .all()
    )
    if recent:
        lines = []
        for e in recent:
            snippet = (e.text or "").replace("\n", " ").strip()
            if len(snippet) > _JOURNAL_SNIP_LEN:
                snippet = snippet[: _JOURNAL_SNIP_LEN] + "…"
            lines.append(
                f"- ENTRY_ID={e.id} | emotion={e.primary_emotion!s} polarity={e.polarity:.2f} | excerpt: {snippet}"
            )
        if payload.citation_mode:
            journal_block = (
                "\n\nRecent journal excerpts (each line is one entry; ENTRY_ID is stable):\n"
                + "\n".join(lines)
                + "\n\nCITATION RULES (mandatory when citation_mode is on):\n"
                "- Whenever you state something grounded in a journal excerpt below, include a SHORT verbatim quote "
                "from that excerpt, then immediately add the citation token [journal:ENTRY_ID] using the exact "
                "ENTRY_ID from the same line. Example: They wrote that work felt \"heavy all week\" "
                "[journal:abc-123-def].\n"
                "- Do not invent ENTRY_IDs; only use IDs that appear above.\n"
                "- If you are not drawing on the excerpts, you do not need citations.\n"
                "- Keep empathy and safety guidance; still do not diagnose.\n"
            )
        else:
            journal_block = (
                "\n\nRecent journal excerpts from this user (private context; do not quote verbatim unless helpful):\n"
                + "\n".join(lines)
            )

    redis_prior = load_chat_turns(thread.id, limit=_SHORT_TERM_MESSAGE_LIMIT)
    if redis_prior:
        short_term_block = format_turns_block(
            redis_prior,
            heading="Recent conversation in this thread (short-term memory):",
        )
    else:
        prior = load_recent_messages(db, thread.id, limit=_SHORT_TERM_MESSAGE_LIMIT)
        short_term_block = format_short_term_block(prior)

    prompt = f"""
You are a kind mental health assistant. Respond with empathy, validation, and gentle coping ideas.
Do not diagnose. Encourage professional help when appropriate. Keep the tone warm and concise.
Use prior context only when it helps continuity; do not invent facts not implied by the notes.

{long_term_block}
{journal_block}
{short_term_block}

User's new message: "{payload.text}"
"""
    response_text = generate_response(prompt)

    append_message(db, thread.id, "user", payload.text)
    append_message(db, thread.id, "assistant", response_text)
    append_chat_turns(
        thread.id,
        [
            {"role": "user", "content": payload.text},
            {"role": "assistant", "content": response_text},
        ],
    )
    touch_thread(db, thread)
    db.commit()

    return ChatResponse(response=response_text, thread_id=thread.id)
