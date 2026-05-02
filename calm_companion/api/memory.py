import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from starlette.responses import Response

from calm_companion.core.security import get_current_user
from calm_companion.db.database import get_db
from calm_companion.models.user import User
from calm_companion.models.user_memory import UserMemory
from calm_companion.schemas.memory import UserMemoryCreate, UserMemoryOut
from calm_companion.services.crisis import log_crisis_if_elevated

router = APIRouter(prefix="/memory", tags=["Memory"])


@router.get("", response_model=list[UserMemoryOut])
def list_memories(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    limit: int = 100,
):
    lim = min(max(limit, 1), 200)
    rows = (
        db.query(UserMemory)
        .filter(UserMemory.user_id == current.id)
        .order_by(UserMemory.created_at.desc())
        .limit(lim)
        .all()
    )
    return rows


@router.post("", response_model=UserMemoryOut)
def add_manual_memory(
    payload: UserMemoryCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    body = payload.content.strip()
    log_crisis_if_elevated(body, context="manual_memory", user_id=current.id)
    mem = UserMemory(
        id=str(uuid.uuid4()),
        user_id=current.id,
        content=body,
        source="manual",
        reference_id=None,
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return mem


@router.delete("/{memory_id}")
def delete_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    row = db.query(UserMemory).filter(UserMemory.id == memory_id, UserMemory.user_id == current.id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
