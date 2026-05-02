from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from calm_companion.core.security import get_current_user
from calm_companion.db.database import get_db
from calm_companion.models.user import User
from calm_companion.schemas.insights import InsightsResponse
from calm_companion.services.insights_service import generate_insights

router = APIRouter(tags=["Insights"])


@router.get("/insights", response_model=InsightsResponse)
def insights(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    return generate_insights(db, current)
