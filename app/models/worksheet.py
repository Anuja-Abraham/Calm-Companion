import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import relationship

from app.db.database import Base


class WorksheetTemplate(Base):
    __tablename__ = "worksheet_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(128), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    form_schema = Column(JSON, nullable=False)

    submissions = relationship("WorksheetSubmission", back_populates="template")


class WorksheetSubmission(Base):
    __tablename__ = "worksheet_submissions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("worksheet_templates.id", ondelete="CASCADE"), nullable=False)
    answers = Column(JSON, nullable=False)
    polarity = Column(Float, nullable=True)
    primary_emotion = Column(String(64), nullable=True)
    emotions = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="worksheet_submissions")
    template = relationship("WorksheetTemplate", back_populates="submissions")
