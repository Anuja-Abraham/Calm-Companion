"""Persist and load long-term user memories (journal / worksheet derived)."""

from __future__ import annotations

import json
import uuid

from sqlalchemy.orm import Session

from app.models.journal import JournalEntry
from app.models.user_memory import UserMemory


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


def record_worksheet_memory(
    db: Session,
    user_id: str,
    *,
    template_slug: str,
    template_title: str,
    submission_id: str,
    answers: dict,
    polarity: float | None = None,
    primary_emotion: str | None = None,
) -> None:
    preview = _clip(json.dumps(answers, ensure_ascii=False), 200)
    tag = ""
    if polarity is not None and primary_emotion:
        tag = f" [{primary_emotion}, polarity {polarity:.2f}]"
    content = f"Worksheet “{template_title}” ({template_slug}){tag}: {preview}"
    mem = UserMemory(
        id=str(uuid.uuid4()),
        user_id=user_id,
        content=content,
        source="worksheet",
        reference_id=submission_id,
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
