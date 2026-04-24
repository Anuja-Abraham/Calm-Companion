import uuid

from sqlalchemy import Column, DateTime, String, func
from sqlalchemy.orm import relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    journals = relationship("JournalEntry", back_populates="user", cascade="all, delete-orphan")
    worksheet_submissions = relationship(
        "WorksheetSubmission", back_populates="user", cascade="all, delete-orphan"
    )
    chat_threads = relationship("ChatThread", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("UserMemory", back_populates="user", cascade="all, delete-orphan")
    spiritual_chats = relationship(
        "SpiritualChatLog", back_populates="user", cascade="all, delete-orphan"
    )
