from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.insights import InsightsResponse
from app.services.insights_service import generate_insights

router = APIRouter(tags=["Insights"])


@router.get("/insights", response_model=InsightsResponse)
def insights(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    return generate_insights(db, current)
