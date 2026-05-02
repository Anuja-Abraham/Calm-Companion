import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from calm_companion.core.security import get_current_user_optional
from calm_companion.db.database import get_db
from calm_companion.models.user import User
from calm_companion.services.crisis import log_crisis_if_elevated
from calm_companion.services.redis_memory import append_spiritual_turns, format_turns_block, load_spiritual_turns
from calm_companion.services.sentiment import analyze_sentiment
from calm_companion.spiritual.detector import DEFAULT_THEME, detect_theme
from calm_companion.spiritual.explainer import explain_verses
from calm_companion.spiritual.db_models import SpiritualChatLog
from calm_companion.spiritual.schemas import (
    LectioRequest,
    LectioResponse,
    SpiritualChatRequest,
    SpiritualChatResponse,
    VerseOut,
)
from calm_companion.spiritual.verse_service import (
    RELIGION_KEYS,
    fetch_verses_for_theme,
    format_teachings_for_prompt,
)

router = APIRouter(prefix="/spiritual", tags=["Spiritual"])


@router.post("/chat", response_model=SpiritualChatResponse)
def spiritual_chat(
    payload: SpiritualChatRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    theme = detect_theme(payload.message)
    polarity, primary_emotion, emotions = analyze_sentiment(payload.message)
    log_crisis_if_elevated(
        payload.message,
        context="spiritual_chat",
        user_id=user.id if user else None,
    )
    verses_map = fetch_verses_for_theme(db, theme)
    teachings_block = format_teachings_for_prompt(verses_map)
    prior_context_block = ""
    if user is not None:
        prior_turns = load_spiritual_turns(user.id, limit=20)
        prior_context_block = format_turns_block(
            prior_turns,
            heading="Recent spiritual conversation with this user (for continuity):",
        )
    explanation = explain_verses(
        theme,
        teachings_block,
        user_message=payload.message,
        prior_context_block=prior_context_block,
    )

    verses_out: dict[str, Optional[VerseOut]] = {
        k: VerseOut.model_validate(v) if v else None for k, v in verses_map.items()
    }

    if user is not None:
        append_spiritual_turns(
            user.id,
            [
                {"role": "user", "content": payload.message},
                {"role": "assistant", "content": explanation},
            ],
        )
        log = SpiritualChatLog(
            id=str(uuid.uuid4()),
            user_id=user.id,
            message=payload.message,
            theme=theme,
            polarity=polarity,
            primary_emotion=primary_emotion,
            emotions=emotions,
        )
        db.add(log)
        db.commit()

    return SpiritualChatResponse(
        theme=theme,
        verses=verses_out,
        explanation=explanation,
        polarity=polarity,
        primary_emotion=primary_emotion,
        emotions=emotions,
    )


def _split_lectio_words(text: str) -> list[str]:
    cleaned = (text or "").replace("\n", " ").strip()
    if not cleaned:
        return []
    parts: list[str] = []
    for raw in cleaned.split():
        w = raw.strip("“”\"'‘’.,;:!?()[]")
        if w:
            parts.append(w)
    return parts


@router.post("/lectio", response_model=LectioResponse)
def lectio_one_word(
    payload: LectioRequest,
    db: Session = Depends(get_db),
):
    """
    Return a single verse split into words for client-side slow lectio.
    No model commentary—verse text only.
    """
    theme = (payload.theme or DEFAULT_THEME).strip().lower() or DEFAULT_THEME
    prefer = (payload.source or "").strip().lower()
    if prefer and prefer not in RELIGION_KEYS:
        prefer = ""

    verses_map = fetch_verses_for_theme(db, theme)
    order = [prefer] if prefer in RELIGION_KEYS else []
    order.extend(k for k in RELIGION_KEYS if k not in order)

    chosen = None
    chosen_key = ""
    for key in order:
        row = verses_map.get(key)
        if row and (row.text or "").strip():
            chosen = row
            chosen_key = key
            break

    if chosen is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No verse found for that theme in the library.",
        )

    ref = f"{chosen.book} {chosen.chapter}:{chosen.verse}"
    words = _split_lectio_words(chosen.text)
    if not words:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verse text is empty.",
        )

    return LectioResponse(
        theme=theme,
        source=chosen_key,
        reference=ref,
        full_text=chosen.text.strip(),
        words=words,
    )
