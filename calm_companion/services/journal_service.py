"""Journal ingestion: sentiment enrichment + background crisis screen (logged only, not returned)."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User
from calm_companion.services.crisis import log_crisis_if_elevated
from calm_companion.services.long_term_memory import record_journal_memory
from calm_companion.services.sentiment import analyze_sentiment


@dataclass
class JournalCreateResult:
    entry: JournalEntry


def create_journal_entry(db: Session, user: User, text: str) -> JournalCreateResult:
    polarity, primary, emotions = analyze_sentiment(text)
    log_crisis_if_elevated(text, context="journal", user_id=user.id)

    entry = JournalEntry(
        user_id=user.id,
        text=text,
        polarity=polarity,
        primary_emotion=primary,
        emotions=emotions,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    record_journal_memory(db, user.id, entry)
    db.commit()
    return JournalCreateResult(entry=entry)
