from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from calm_companion.core.security import get_current_user, require_same_user
from calm_companion.db.database import get_db
from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User
from calm_companion.schemas.journal import (
    JournalCreateRequest,
    JournalCreateResponse,
    JournalEntryOut,
    JournalStatsResponse,
)
from calm_companion.services.journal_service import create_journal_entry

router = APIRouter(prefix="/journal", tags=["Journal"])


@router.get("/stats", response_model=JournalStatsResponse)
def journal_stats_me(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Stats for the authenticated user (alias for GET /journal/{user_id}/stats)."""
    return _journal_stats_for_user(db, current.id)


@router.get("/{user_id}/stats", response_model=JournalStatsResponse)
def journal_stats(
    user_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    require_same_user(current, user_id)
    return _journal_stats_for_user(db, user_id)


def _journal_stats_for_user(db: Session, user_id: str) -> JournalStatsResponse:
    rows = db.query(JournalEntry).filter(JournalEntry.user_id == user_id).all()
    if not rows:
        return JournalStatsResponse(
            entry_count=0,
            average_polarity=None,
            most_common_primary_emotion=None,
            primary_emotion_counts={},
        )
    polarities = [r.polarity for r in rows]
    counts = Counter(r.primary_emotion for r in rows)
    most_common = counts.most_common(1)[0][0]
    return JournalStatsResponse(
        entry_count=len(rows),
        average_polarity=sum(polarities) / len(polarities),
        most_common_primary_emotion=most_common,
        primary_emotion_counts=dict(counts),
    )


@router.post("", response_model=JournalCreateResponse)
def create_journal(
    payload: JournalCreateRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    result = create_journal_entry(db, current, payload.text)
    return JournalCreateResponse(entry=JournalEntryOut.model_validate(result.entry))


@router.get("/{user_id}", response_model=list[JournalEntryOut])
def list_journals(
    user_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    require_same_user(current, user_id)
    rows = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user_id)
        .order_by(JournalEntry.created_at.desc())
        .all()
    )
    return rows


@router.delete("/{user_id}/{entry_id}")
def delete_journal(
    user_id: str,
    entry_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    require_same_user(current, user_id)
    entry = (
        db.query(JournalEntry)
        .filter(JournalEntry.id == entry_id, JournalEntry.user_id == user_id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
