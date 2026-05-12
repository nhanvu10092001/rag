import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Integer, Text, ForeignKey
from sqlalchemy.sql import func

from database import Base


class ChatThread(Base):
    __tablename__ = "chat_threads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(String(64), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=True)
    system_prompt = Column(Text, nullable=True)  # Custom AI behavior per thread
    conversation_summary = Column(Text, nullable=True)  # AI-3: compressed summary of older messages
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(64), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    message_metadata = Column(Text, nullable=True)  # JSON string
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ThreadFile(Base):
    __tablename__ = "thread_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(64), nullable=False, index=True)
    user_id = Column(String(64), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=True, index=True)
    file_id = Column(String, unique=True, nullable=False, index=True)
    file_name = Column(String, nullable=True)
    file_type = Column(String, nullable=False)
    s3_path = Column(String, nullable=False)
    # RAG indexing status
    is_indexed = Column(Boolean, default=False)
    indexing_status = Column(String, default="pending")  # pending, indexing, completed, failed
    indexing_error = Column(Text, nullable=True)
    indexed_chunks = Column(Integer, default=0)
    collection_name = Column(String, nullable=True)  # = thread_id for per-thread RAG
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MessageFeedback(Base):
    """RT-5: User feedback (thumbs up/down) on AI messages."""
    __tablename__ = "message_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(Integer, nullable=False, index=True)  # FK to chat_messages.id
    thread_id = Column(String(64), nullable=False, index=True)
    user_id = Column(String(64), nullable=False, index=True)
    rating = Column(Integer, nullable=False)  # 1 = thumbs down, 5 = thumbs up
    feedback_text = Column(Text, nullable=True)  # optional written feedback
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
