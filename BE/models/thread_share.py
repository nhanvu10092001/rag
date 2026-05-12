from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from database import Base

class ThreadShare(Base):
    __tablename__ = "thread_shares"

    id = Column(Integer, primary_key=True, autoincrement=True)
    share_id = Column(String(50), unique=True, nullable=False, index=True)
    thread_id = Column(String(50), nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
