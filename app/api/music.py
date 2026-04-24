from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.journal import JournalEntry
from app.models.user import User
from app.schemas.music import (
    MusicFromJournalOverrides,
    MusicFromProfileOverrides,
    MusicGenresResponse,
    MusicRecommendRequest,
    MusicRecommendResponse,
)
from app.services.emotional_profile import build_blended_profile
from app.services.music import MOODS, OUTCOMES, PRIMARIES, mood_params_from_journal, mood_params_from_sentiment, recommend_tracks

router = APIRouter(prefix="/music", tags=["Music"])


@router.post("/recommend", response_model=MusicRecommendResponse)
def recommend(payload: MusicRecommendRequest):
    tracks = recommend_tracks(payload.mood, payload.primary, payload.desired_outcome)
    return MusicRecommendResponse(
        mood=payload.mood,
        primary=payload.primary,
        desired_outcome=payload.desired_outcome,
        tracks=tracks,
    )


@router.post("/recommend/from-journal", response_model=MusicRecommendResponse)
def recommend_from_journal(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    overrides: Annotated[MusicFromJournalOverrides | None, Body()] = None,
):
    """Use the latest journal entry's stored sentiment to pick mood/primary/outcome → tracks."""
    entry = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == current.id)
        .order_by(JournalEntry.created_at.desc())
        .first()
    )
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No journal entries yet; create one with POST /journal first.",
        )
    mood, primary, outcome = mood_params_from_journal(entry.polarity, entry.primary_emotion)
    if overrides and overrides.desired_outcome:
        outcome = overrides.desired_outcome.strip().lower()
    tracks = recommend_tracks(mood, primary, outcome)
    return MusicRecommendResponse(
        mood=mood,
        primary=primary,
        desired_outcome=outcome,
        tracks=tracks,
    )


@router.post("/recommend/from-profile", response_model=MusicRecommendResponse)
def recommend_from_profile(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    overrides: Annotated[MusicFromProfileOverrides | None, Body()] = None,
):
    """
    Blend sentiment from your latest journal entry, worksheet submission, and spiritual chat,
    then map to the same curated playlists as /music/recommend.
    """
    prof = build_blended_profile(db, current.id)
    if not prof:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No journal, worksheet, or spiritual chat yet; add at least one to build a profile.",
        )
    mood, primary, outcome = mood_params_from_sentiment(prof.polarity, prof.primary_emotion)
    if overrides and overrides.desired_outcome:
        outcome = overrides.desired_outcome.strip().lower()
    tracks = recommend_tracks(mood, primary, outcome)
    return MusicRecommendResponse(
        mood=mood,
        primary=primary,
        desired_outcome=outcome,
        tracks=tracks,
    )


@router.get("/genres", response_model=MusicGenresResponse)
def genres():
    return MusicGenresResponse(moods=MOODS, primaries=PRIMARIES, outcomes=OUTCOMES)
