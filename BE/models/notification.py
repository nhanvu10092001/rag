"""RT-4: In-app notification system — notifications for async events."""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime
from sqlalchemy.sql import func

from database import Base


class Notification(Base):
    """In-app notification for a user."""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, default="system")  # system, indexing, chat, admin
    is_read = Column(Boolean, default=False)
    action_url = Column(String(500), nullable=True)  # Optional deep link (e.g., /chat/thread-id)
    icon = Column(String(10), nullable=True, default="🔔")  # Emoji icon
    created_at = Column(DateTime(timezone=True), server_default=func.now())
