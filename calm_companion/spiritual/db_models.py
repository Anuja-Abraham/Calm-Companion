import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import relationship

from calm_companion.db.database import Base


class SpiritualVerse(Base):
    __tablename__ = "spiritual_verses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    theme = Column(String(128), nullable=False, index=True)
    religion = Column(String(64), nullable=False, index=True)
    book = Column(String(256), nullable=False)
    chapter = Column(String(32), nullable=False)
    verse = Column(String(64), nullable=False)
    text = Column(Text, nullable=False)


class SpiritualChatLog(Base):
    """User spiritual chat turns with sentiment (ties into journal wellness profile)."""

    __tablename__ = "spiritual_chat_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    message = Column(Text, nullable=False)
    theme = Column(String(128), nullable=False, index=True)
    polarity = Column(Float, nullable=False)
    primary_emotion = Column(String(64), nullable=False)
    emotions = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="spiritual_chats")
