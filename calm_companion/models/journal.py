import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, JSON, String, Text, func
from sqlalchemy.orm import relationship

from calm_companion.db.database import Base


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (Index("ix_journal_entries_user_created_at", "user_id", "created_at"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    polarity = Column(Float, nullable=False)
    primary_emotion = Column(String(64), nullable=False)
    emotions = Column(JSON, nullable=False)

    user = relationship("User", back_populates="journals")
