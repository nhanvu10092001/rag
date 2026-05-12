"""RT-6: Thread sharing — shareable read-only links for chat threads.

Adds:
- ThreadShare model with share_token, access_level (public/team/private)
- Endpoints: create share link, revoke, get shared thread (no auth required for public)
"""

import uuid
import secrets
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import Session

from database import Base, get_db
from auth.utils import gettoken, get_user_from_token
from .thread_manager import thread_manager
from .models import ChatThread, ChatMessage
from logs import logger

router = APIRouter(prefix="/chatbot", tags=["CHATBOT"])


# ── Model ────────────────────────────────────────────────────────────────────

class ThreadShare(Base):
    """RT-6: Shareable link for a chat thread."""
    __tablename__ = "thread_shares"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(64), nullable=False, index=True)
    share_token = Column(String(64), unique=True, nullable=False, index=True)
    created_by = Column(String(64), nullable=False)
    access_level = Column(String(20), nullable=False, default="public")  # public, team, private
    is_active = Column(Boolean, default=True)
    view_count = Column(Integer, default=0)
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Optional expiry
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ── Schemas ──────────────────────────────────────────────────────────────────

class CreateShareRequest(BaseModel):
    access_level: str = Field("public", description="public | team | private")
    expires_hours: Optional[int] = Field(None, ge=1, le=720, description="Hours until link expires (max 30 days)")


class ShareResponse(BaseModel):
    share_token: str
    share_url: str
    access_level: str
    view_count: int
    is_active: bool
    expires_at: Optional[datetime] = None
    created_at: datetime


class SharedThreadResponse(BaseModel):
    thread_title: Optional[str]
    messages: List[dict]
    message_count: int
    shared_at: datetime


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/threads/{thread_id}/share", response_model=ShareResponse)
async def create_share_link(
    thread_id: str,
    body: CreateShareRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """RT-6: Create a shareable read-only link for a thread."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Thread not found or access denied")

    if body.access_level not in ("public", "team", "private"):
        raise HTTPException(status_code=400, detail="access_level must be: public, team, or private")

    # Generate unique share token
    share_token = secrets.token_urlsafe(32)

    # Calculate expiry
    expires_at = None
    if body.expires_hours:
        from datetime import timedelta
        expires_at = datetime.utcnow() + timedelta(hours=body.expires_hours)

    share = ThreadShare(
        thread_id=thread_id,
        share_token=share_token,
        created_by=user_id,
        access_level=body.access_level,
        expires_at=expires_at,
    )
    db_session.add(share)
    db_session.commit()
    db_session.refresh(share)

    # Build share URL (frontend will handle this route)
    base_url = str(request.base_url).rstrip("/")
    share_url = f"{base_url}/shared/{share_token}"

    logger.info(f"Share link created: thread={thread_id}, token={share_token[:8]}..., access={body.access_level}")

    return ShareResponse(
        share_token=share.share_token,
        share_url=share_url,
        access_level=share.access_level,
        view_count=share.view_count,
        is_active=share.is_active,
        expires_at=share.expires_at,
        created_at=share.created_at,
    )


@router.get("/threads/{thread_id}/shares")
async def list_thread_shares(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """List all share links for a thread."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Access denied")

    shares = (
        db_session.query(ThreadShare)
        .filter(ThreadShare.thread_id == thread_id, ThreadShare.is_active == True)
        .order_by(ThreadShare.created_at.desc())
        .all()
    )

    base_url = str(request.base_url).rstrip("/")
    return [
        {
            "share_token": s.share_token,
            "share_url": f"{base_url}/shared/{s.share_token}",
            "access_level": s.access_level,
            "view_count": s.view_count,
            "is_active": s.is_active,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in shares
    ]


@router.delete("/shares/{share_token}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_share_link(
    share_token: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Revoke (deactivate) a share link."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    share = db_session.query(ThreadShare).filter(ThreadShare.share_token == share_token).first()
    if not share:
        raise HTTPException(status_code=404, detail="Share link not found")
    if share.created_by != user_id:
        raise HTTPException(status_code=403, detail="Only the creator can revoke this link")

    share.is_active = False
    db_session.commit()
    logger.info(f"Share link revoked: {share_token[:8]}...")


@router.get("/shared/{share_token}", response_model=SharedThreadResponse)
async def get_shared_thread(
    share_token: str,
    db_session: Session = Depends(get_db),
):
    """RT-6: View a shared thread (no auth required for public links).

    Returns read-only thread content with messages.
    """
    share = (
        db_session.query(ThreadShare)
        .filter(ThreadShare.share_token == share_token, ThreadShare.is_active == True)
        .first()
    )
    if not share:
        raise HTTPException(status_code=404, detail="Share link not found or expired")

    # Check expiry
    if share.expires_at and share.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="This share link has expired")

    # Get thread
    thread = (
        db_session.query(ChatThread)
        .filter(ChatThread.thread_id == share.thread_id, ChatThread.is_active == True)
        .first()
    )
    if not thread:
        raise HTTPException(status_code=404, detail="Thread no longer exists")

    # Get messages
    messages = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.thread_id == share.thread_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    # Increment view count
    share.view_count = (share.view_count or 0) + 1
    db_session.commit()

    return SharedThreadResponse(
        thread_title=thread.title,
        messages=[
            {
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
            }
            for msg in messages
        ],
        message_count=len(messages),
        shared_at=share.created_at,
    )
