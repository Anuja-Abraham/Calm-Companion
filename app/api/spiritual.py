import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user_optional
from app.db.database import get_db
from app.models.user import User
from app.services.crisis import log_crisis_if_elevated
from app.services.redis_memory import append_spiritual_turns, format_turns_block, load_spiritual_turns
from app.services.sentiment import analyze_sentiment
from app.spiritual.detector import detect_theme
from app.spiritual.explainer import explain_verses
from app.spiritual.db_models import SpiritualChatLog
from app.spiritual.schemas import SpiritualChatRequest, SpiritualChatResponse, VerseOut
from app.spiritual.verse_service import fetch_verses_for_theme, verses_to_prompt_dict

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
    prompt_verses = verses_to_prompt_dict(verses_map)
    prior_context_block = ""
    if user is not None:
        prior_turns = load_spiritual_turns(user.id, limit=20)
        prior_context_block = format_turns_block(
            prior_turns,
            heading="Recent spiritual conversation with this user (for continuity):",
        )
    explanation = explain_verses(
        theme,
        prompt_verses,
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
