from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, require_same_user
from app.db.database import get_db
from app.models.user import User
from app.models.worksheet import WorksheetSubmission, WorksheetTemplate
from app.schemas.worksheet import (
    WorksheetSubmissionOut,
    WorksheetSubmissionUpdate,
    WorksheetSubmitRequest,
    WorksheetSuggestionOut,
    WorksheetTemplateCreate,
    WorksheetTemplateOut,
)
from app.services.crisis import log_crisis_if_elevated
from app.services.emotional_profile import answers_to_text, build_blended_profile, resolve_worksheet_suggestions
from app.services.long_term_memory import record_worksheet_memory
from app.services.sentiment import analyze_sentiment
from app.services.worksheet_seed import seed_worksheet_templates

router = APIRouter(prefix="/worksheets", tags=["Worksheets"])


def _submission_out(row: WorksheetSubmission) -> WorksheetSubmissionOut:
    slug = row.template.slug if row.template else None
    em = row.emotions if isinstance(row.emotions, dict) else None
    return WorksheetSubmissionOut(
        id=row.id,
        user_id=row.user_id,
        template_id=row.template_id,
        template_slug=slug,
        answers=row.answers,
        polarity=row.polarity,
        primary_emotion=row.primary_emotion,
        emotions=em,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.post("/templates", response_model=WorksheetTemplateOut)
def create_template(
    payload: WorksheetTemplateCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if db.query(WorksheetTemplate).filter(WorksheetTemplate.slug == payload.slug).first():
        raise HTTPException(status_code=400, detail="Template slug already exists")
    t = WorksheetTemplate(
        slug=payload.slug,
        title=payload.title,
        description=payload.description,
        form_schema=payload.form_schema,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.get("/templates", response_model=list[WorksheetTemplateOut])
def list_templates(db: Session = Depends(get_db)):
    return db.query(WorksheetTemplate).order_by(WorksheetTemplate.id.asc()).all()


@router.get("/suggestions", response_model=list[WorksheetSuggestionOut])
def worksheet_suggestions(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """
    Rank seeded (or custom) templates using the blended sentiment profile
    (latest journal + worksheet + spiritual chat).
    """
    prof = build_blended_profile(db, current.id)
    if prof:
        pol, prim = prof.polarity, prof.primary_emotion
    else:
        pol, prim = 0.0, "neutral"
    ranked = resolve_worksheet_suggestions(db, prim, pol)
    return [
        WorksheetSuggestionOut(
            slug=t.slug,
            title=t.title,
            description=t.description,
            reason=reason,
            rank=i + 1,
        )
        for i, (t, reason) in enumerate(ranked)
    ]


@router.post("/seed")
def seed_templates(db: Session = Depends(get_db), _current: User = Depends(get_current_user)):
    n = seed_worksheet_templates(db)
    return {"inserted": n, "message": "Templates already present" if n == 0 else "Seeded default templates"}


@router.post("", response_model=WorksheetSubmissionOut)
def submit_worksheet(
    payload: WorksheetSubmitRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    template = db.query(WorksheetTemplate).filter(WorksheetTemplate.slug == payload.template_slug).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    text = answers_to_text(payload.answers)
    pol, prim, emo = analyze_sentiment(text or "neutral")
    log_crisis_if_elevated(text, context="worksheet_submit", user_id=current.id)
    sub = WorksheetSubmission(
        user_id=current.id,
        template_id=template.id,
        answers=payload.answers,
        polarity=pol,
        primary_emotion=prim,
        emotions=emo,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    sub = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.id == sub.id)
        .first()
    )
    if sub and sub.template:
        record_worksheet_memory(
            db,
            current.id,
            template_slug=sub.template.slug,
            template_title=sub.template.title,
            submission_id=sub.id,
            answers=sub.answers if isinstance(sub.answers, dict) else {},
            polarity=sub.polarity,
            primary_emotion=sub.primary_emotion,
        )
        db.commit()
    return _submission_out(sub)


@router.get("/{user_id}", response_model=list[WorksheetSubmissionOut])
def list_submissions(
    user_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    require_same_user(current, user_id)
    rows = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.user_id == user_id)
        .order_by(WorksheetSubmission.created_at.desc())
        .all()
    )
    return [_submission_out(r) for r in rows]


@router.get("/item/{submission_id}", response_model=WorksheetSubmissionOut)
def get_submission(
    submission_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    row = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.id == submission_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    require_same_user(current, row.user_id)
    return _submission_out(row)


@router.put("/item/{submission_id}", response_model=WorksheetSubmissionOut)
def update_submission(
    submission_id: str,
    payload: WorksheetSubmissionUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    row = db.query(WorksheetSubmission).filter(WorksheetSubmission.id == submission_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    require_same_user(current, row.user_id)
    row.answers = payload.answers
    text = answers_to_text(payload.answers if isinstance(payload.answers, dict) else {})
    pol, prim, emo = analyze_sentiment(text or "neutral")
    log_crisis_if_elevated(text, context="worksheet_update", user_id=current.id)
    row.polarity = pol
    row.primary_emotion = prim
    row.emotions = emo
    row.updated_at = datetime.now(timezone.utc)
    db.add(row)
    db.commit()
    db.refresh(row)
    row = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.id == submission_id)
        .first()
    )
    return _submission_out(row)


@router.delete("/item/{submission_id}")
def delete_submission(
    submission_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    row = db.query(WorksheetSubmission).filter(WorksheetSubmission.id == submission_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    require_same_user(current, row.user_id)
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
