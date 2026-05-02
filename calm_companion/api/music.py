from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from calm_companion.core.security import get_current_user
from calm_companion.db.database import get_db
from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User
from calm_companion.schemas.music import (
    MusicFromJournalOverrides,
    MusicFromProfileOverrides,
    MusicGenresResponse,
    MusicRecommendRequest,
    MusicRecommendResponse,
)
from calm_companion.services.emotional_profile import build_blended_profile
from calm_companion.services.music import (
    MOODS,
    OUTCOMES,
    PRIMARIES,
    mood_params_from_journal,
    mood_params_from_sentiment,
    recommend_tracks,
    with_silence_slots,
)

router = APIRouter(prefix="/music", tags=["Music"])


def _maybe_silence(
    tracks: list,
    *,
    include: bool,
    seconds: int,
) -> list:
    if include:
        return with_silence_slots(tracks, seconds)
    return tracks


@router.post("/recommend", response_model=MusicRecommendResponse)
def recommend(payload: MusicRecommendRequest):
    tracks = recommend_tracks(payload.mood, payload.primary, payload.desired_outcome)
    tracks = _maybe_silence(
        tracks,
        include=payload.include_silence_slots,
        seconds=payload.silence_slot_seconds,
    )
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
    inc = bool(overrides and overrides.include_silence_slots)
    sec = overrides.silence_slot_seconds if overrides else 75
    tracks = _maybe_silence(tracks, include=inc, seconds=sec)
    return MusicRecommendResponse(
        mood=mood,
        primary=primary,
        desired_outcome=outcome,
        tracks=tracks,
    )


@router.get("/recommend/from-journal", response_model=MusicRecommendResponse)
def recommend_from_journal_get(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    desired_outcome: str | None = None,
    include_silence_slots: bool = Query(default=False),
    silence_slot_seconds: int = Query(default=75, ge=30, le=300),
):
    """Same as POST /recommend/from-journal for simple clients (optional query flags)."""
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
    if desired_outcome and desired_outcome.strip():
        outcome = desired_outcome.strip().lower()
    tracks = recommend_tracks(mood, primary, outcome)
    tracks = _maybe_silence(
        tracks,
        include=include_silence_slots,
        seconds=silence_slot_seconds,
    )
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
    Blend sentiment from your latest journal entry and spiritual chat,
    then map to the same curated playlists as /music/recommend.
    """
    prof = build_blended_profile(db, current.id)
    if not prof:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No journal or spiritual chat yet; add at least one to build a profile.",
        )
    mood, primary, outcome = mood_params_from_sentiment(prof.polarity, prof.primary_emotion)
    if overrides and overrides.desired_outcome:
        outcome = overrides.desired_outcome.strip().lower()
    tracks = recommend_tracks(mood, primary, outcome)
    inc = bool(overrides and overrides.include_silence_slots)
    sec = overrides.silence_slot_seconds if overrides else 75
    tracks = _maybe_silence(tracks, include=inc, seconds=sec)
    return MusicRecommendResponse(
        mood=mood,
        primary=primary,
        desired_outcome=outcome,
        tracks=tracks,
    )


@router.get("/genres", response_model=MusicGenresResponse)
def genres():
    return MusicGenresResponse(moods=MOODS, primaries=PRIMARIES, outcomes=OUTCOMES)
