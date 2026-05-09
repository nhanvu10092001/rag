"""
UserApiKey — Per-user, per-provider encrypted API keys.

Each user may store one API key per provider (e.g. one OpenAI key, one
Google key, etc.).  Keys are encrypted at rest with Fernet via
``auth.crypto``.  The combination ``(user_id, provider)`` is unique.
"""

from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func

from database import Base


class UserApiKey(Base):
    __tablename__ = "user_api_keys"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)  # "openai" | "google" | "anthropic" | "qwen"
    encrypted_key = Column(Text, nullable=False)  # Fernet encrypted
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "provider", name="uq_user_provider"),
    )

    def __repr__(self):
        return f"<UserApiKey user_id={self.user_id} provider={self.provider}>"
