"""INT-1: PromptTemplate model — pre-built and user-created prompt templates."""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from database import Base


class PromptTemplate(Base):
    """Reusable prompt template with category classification."""
    __tablename__ = "prompt_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False, index=True)  # coding, writing, analysis, translation, education, business
    content = Column(Text, nullable=False)  # The actual prompt text
    is_public = Column(Boolean, default=True)  # Visible to all users
    is_builtin = Column(Boolean, default=False)  # System-provided, not editable
    author_id = Column(String(64), nullable=True, index=True)  # NULL for built-in templates
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
