"""INT-2: ChatPersona model — pre-configured AI personalities."""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime
from sqlalchemy.sql import func

from database import Base


class ChatPersona(Base):
    """Pre-configured AI personality with system prompt, avatar, and behavior settings."""
    __tablename__ = "chat_personas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    avatar_emoji = Column(String(10), nullable=False, default="🤖")  # Emoji avatar
    system_prompt = Column(Text, nullable=False)  # Core personality prompt
    welcome_message = Column(Text, nullable=True)  # First message shown to user
    category = Column(String(50), nullable=False, index=True)  # development, creative, business, education, general
    is_public = Column(Boolean, default=True)
    is_builtin = Column(Boolean, default=False)
    author_id = Column(String(64), nullable=True, index=True)
    usage_count = Column(Integer, default=0)
    color = Column(String(7), nullable=True)  # Hex color for UI accent (e.g. #6366F1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
