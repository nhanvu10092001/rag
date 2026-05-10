"""
AuditLog — Immutable record of user actions for compliance and debugging.

Tracks login, data mutations, admin actions, and security-sensitive events.
Each row captures who did what, when, and from which IP address.
"""

from sqlalchemy import Column, String, Integer, Text, DateTime, Index
from sqlalchemy.sql import func

from database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True, index=True)  # nullable for anonymous/system actions
    username = Column(String(50), nullable=True)  # denormalized for fast display
    action = Column(String(100), nullable=False, index=True)  # e.g. "login", "create_thread", "delete_file"
    resource_type = Column(String(50), nullable=True)  # e.g. "thread", "file", "account"
    resource_id = Column(String(255), nullable=True)  # ID of the affected resource
    details = Column(Text, nullable=True)  # JSON string with extra context
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(String(500), nullable=True)
    status = Column(String(20), default="success")  # "success" | "failure"
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    __table_args__ = (
        Index("ix_audit_logs_user_action", "user_id", "action"),
        Index("ix_audit_logs_created_at_desc", created_at.desc()),
    )

    def __repr__(self):
        return f"<AuditLog {self.action} user={self.user_id} at {self.created_at}>"
