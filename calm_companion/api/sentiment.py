from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from calm_companion.core.security import get_current_user
from calm_companion.db.database import get_db
from calm_companion.models.user import User
from calm_companion.schemas.sentiment import (
    SentimentRequest,
    SentimentResponse,
    SentimentSourceOut,
    WellnessProfileResponse,
)
from calm_companion.services.crisis import log_crisis_if_elevated
from calm_companion.services.emotional_profile import build_blended_profile
from calm_companion.services.sentiment import analyze_sentiment

router = APIRouter(prefix="/sentiment", tags=["Sentiment"])


@router.get("/profile", response_model=WellnessProfileResponse)
def wellness_profile(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Blended sentiment from journal + spiritual chat (same signal music profile uses)."""
    p = build_blended_profile(db, current.id)
    if not p:
        return WellnessProfileResponse(
            blended_polarity=0.0,
            blended_primary_emotion="neutral",
            blended_emotions={"neutral": 1.0},
            sources=[],
        )
    sources = [
        SentimentSourceOut(
            kind=s.kind,
            ref_id=s.ref_id,
            polarity=s.polarity,
            primary_emotion=s.primary_emotion,
            weight=s.weight,
            note=s.note,
        )
        for s in p.sources
    ]
    return WellnessProfileResponse(
        blended_polarity=p.polarity,
        blended_primary_emotion=p.primary_emotion,
        blended_emotions=p.emotions,
        sources=sources,
    )


@router.post("", response_model=SentimentResponse)
def analyze(payload: SentimentRequest):
    polarity, primary, emotions = analyze_sentiment(payload.text)
    log_crisis_if_elevated(payload.text, context="sentiment", user_id=None)
    return SentimentResponse(polarity=polarity, primary=primary, emotions=emotions)
