"""ENT-7: Webhook outgoing — model and service for sending events to external services."""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime
from sqlalchemy.sql import func

from database import Base


class WebhookEndpoint(Base):
    """User-configured webhook endpoint for outgoing event notifications."""
    __tablename__ = "webhook_endpoints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    url = Column(String(500), nullable=False)
    secret = Column(String(128), nullable=True)  # HMAC signing secret
    events = Column(Text, nullable=False, default="*")  # Comma-separated: indexing.done,message.new,*
    is_active = Column(Boolean, default=True)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    failure_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
