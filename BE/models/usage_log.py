"""
UsageLog — Per-request LLM usage tracking for billing and analytics.

Records token consumption for every chat completion request. Aggregation
queries on this table power the admin usage dashboard and per-user billing.
"""

from sqlalchemy import Column, String, Integer, Text, DateTime, Index
from sqlalchemy.sql import func

from database import Base


class UsageLog(Base):
    __tablename__ = "usage_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    thread_id = Column(String(64), nullable=True, index=True)
    model_id = Column(String(100), nullable=False, index=True)  # e.g. "gpt-4o-mini"
    provider = Column(String(50), nullable=False)  # e.g. "openai"
    tokens_prompt = Column(Integer, default=0)
    tokens_completion = Column(Integer, default=0)
    tokens_total = Column(Integer, default=0)
    endpoint = Column(String(100), nullable=True)  # e.g. "/chatbot/chat/stream"
    duration_ms = Column(Integer, nullable=True)  # Request duration in milliseconds
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    __table_args__ = (
        Index("ix_usage_logs_user_model", "user_id", "model_id"),
        Index("ix_usage_logs_created_at_desc", created_at.desc()),
    )

    def __repr__(self):
        return f"<UsageLog user={self.user_id} model={self.model_id} tokens={self.tokens_total}>"
