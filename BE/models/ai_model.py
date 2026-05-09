"""
AIModel — Registry of available AI/LLM models.

Each row represents a model offered by a specific provider (OpenAI, Google,
Anthropic, Qwen, Ollama, …). Admins seed this table; users pick models from
it at chat time.  The ``provider`` column links to the ``user_api_keys``
table so that we can verify the user actually has a key for the chosen
model's provider.
"""

from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime
from sqlalchemy.sql import func

from database import Base


class AIModel(Base):
    __tablename__ = "ai_models"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String(100), unique=True, nullable=False, index=True)  # e.g. "gpt-4o"
    name = Column(String(200), nullable=False)  # Display name: "GPT-4o"
    provider = Column(String(50), nullable=False, index=True)  # "openai" | "google" | "anthropic" | "qwen" | "ollama"
    is_active = Column(Boolean, default=True)  # Admin can disable a model
    is_chat = Column(Boolean, default=True)  # Supports chat completions?
    is_vision = Column(Boolean, default=False)  # Supports vision input?
    context_window = Column(Integer, default=4096)  # Max context tokens
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=0)  # Lower = shown first
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<AIModel {self.model_id} ({self.provider})>"
