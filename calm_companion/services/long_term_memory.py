"""Persist and load long-term user memories (journal-derived)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from calm_companion.models.journal import JournalEntry
from calm_companion.models.user_memory import UserMemory


def _clip(text: str, max_len: int) -> str:
    t = (text or "").replace("\n", " ").strip()
    if len(t) <= max_len:
        return t
    return t[: max_len - 1] + "…"


def record_journal_memory(db: Session, user_id: str, entry: JournalEntry) -> None:
    snippet = _clip(entry.text, 240)
    content = (
        f"Journal ({entry.primary_emotion}, polarity {entry.polarity:.2f}): {snippet}"
    )
    mem = UserMemory(
        id=str(uuid.uuid4()),
        user_id=user_id,
        content=content,
        source="journal",
        reference_id=entry.id,
    )
    db.add(mem)


def load_memory_prompt_block(db: Session, user_id: str, *, limit: int = 12) -> str:
    rows = (
        db.query(UserMemory)
        .filter(UserMemory.user_id == user_id)
        .order_by(UserMemory.created_at.desc())
        .limit(limit)
        .all()
    )
    if not rows:
        return ""
    lines = [f"- [{m.source}] {m.content}" for m in reversed(rows)]
    return "\n\nLong-term memory notes (factual snippets from past activity; do not over-infer):\n" + "\n".join(lines)
