import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.gemini import generate_response
from app.core.security import get_current_user, require_same_user
from app.db.database import get_db
from app.models.user import User
from app.models.worksheet import WorksheetSubmission
from app.schemas.worksheet_ai import WorksheetAIRequest, WorksheetAIResponse
from app.services.crisis import log_crisis_if_elevated

router = APIRouter(prefix="/worksheet-ai", tags=["Worksheet AI"])


@router.post("", response_model=WorksheetAIResponse)
def worksheet_ai_feedback(
    payload: WorksheetAIRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    row = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.id == payload.submission_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    require_same_user(current, row.user_id)
    template = row.template
    if not template:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Template missing")

    try:
        ws_text = json.dumps(row.answers, ensure_ascii=False) if row.answers is not None else ""
    except (TypeError, ValueError):
        ws_text = str(row.answers)
    log_crisis_if_elevated(ws_text, context="worksheet_ai", user_id=current.id)

    prompt = f"""
You are a supportive mental health coach (not a doctor). The user completed a structured worksheet.

Worksheet title: {template.title}
Worksheet slug: {template.slug}
Brief description: {template.description or "n/a"}

Their answers (JSON):
{row.answers}

Give warm, concise feedback: validate effort, highlight one strength you notice, and suggest 1–2 gentle next steps.
Do not diagnose disorders. If content suggests self-harm or suicide, urge immediate contact with local emergency or a crisis line.
"""
    feedback = generate_response(prompt)
    return WorksheetAIResponse(
        submission_id=row.id,
        template_title=template.title,
        template_slug=template.slug,
        feedback=feedback,
    )
