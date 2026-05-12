"""INT-4: Chat branching — fork a thread at any message to create 'what-if' branches.

Adds a fork endpoint that creates a new thread by copying messages up to a specified
message, allowing users to explore alternative conversation paths.
"""

import uuid
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from .thread_manager import thread_manager
from models.chat import ChatThread, ChatMessage
from logs import logger

router = APIRouter(prefix="/chatbot", tags=["CHATBOT"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class ForkThreadRequest(BaseModel):
    message_id: Optional[int] = Field(None, description="Fork at this message ID. If null, fork entire thread.")
    title: Optional[str] = Field(None, max_length=255, description="Title for the forked thread")


class ForkThreadResponse(BaseModel):
    original_thread_id: str
    forked_thread_id: str
    messages_copied: int
    title: str
    fork_point_message_id: Optional[int] = None


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/threads/{thread_id}/fork", response_model=ForkThreadResponse)
async def fork_thread(
    thread_id: str,
    body: ForkThreadRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """INT-4: Fork a thread at a specific message to create a new branch.

    If message_id is provided, only messages up to (and including) that message
    are copied. If not provided, the entire thread is forked.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify access to original thread
    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Thread not found or access denied")

    # Get original thread
    original_thread = (
        db_session.query(ChatThread)
        .filter(ChatThread.thread_id == thread_id, ChatThread.is_active == True)
        .first()
    )
    if not original_thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    # Get messages to copy
    msg_query = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.created_at.asc())
    )

    if body.message_id:
        # Find the fork point message
        fork_msg = db_session.query(ChatMessage).filter(ChatMessage.id == body.message_id).first()
        if not fork_msg or fork_msg.thread_id != thread_id:
            raise HTTPException(status_code=404, detail="Message not found in this thread")
        # Get all messages up to and including the fork point
        msg_query = msg_query.filter(ChatMessage.id <= body.message_id)

    messages_to_copy = msg_query.all()

    if not messages_to_copy:
        raise HTTPException(status_code=400, detail="No messages to fork")

    # Create new thread
    new_thread_id = str(uuid.uuid4())
    fork_title = body.title or f"Fork of {original_thread.title or 'Untitled'}"

    new_thread = ChatThread(
        thread_id=new_thread_id,
        user_id=user_id,
        title=fork_title,
        system_prompt=original_thread.system_prompt,
        is_active=True,
    )
    db_session.add(new_thread)

    # Copy messages
    for msg in messages_to_copy:
        new_msg = ChatMessage(
            thread_id=new_thread_id,
            role=msg.role,
            content=msg.content,
            message_metadata=msg.message_metadata,
        )
        db_session.add(new_msg)

    db_session.commit()

    logger.info(
        f"Thread forked: {thread_id} → {new_thread_id}, "
        f"{len(messages_to_copy)} messages, fork_at={body.message_id}, user={user_id}"
    )

    return ForkThreadResponse(
        original_thread_id=thread_id,
        forked_thread_id=new_thread_id,
        messages_copied=len(messages_to_copy),
        title=fork_title,
        fork_point_message_id=body.message_id,
    )


@router.get("/threads/{thread_id}/branches")
async def list_thread_branches(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """List all threads that were forked from this thread.

    This searches for threads whose title starts with 'Fork of' and were
    created by the same user. In a production system, you'd use a
    parent_thread_id FK, but for now this convention-based approach works.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get the original thread title
    original = (
        db_session.query(ChatThread)
        .filter(ChatThread.thread_id == thread_id)
        .first()
    )
    if not original:
        return []

    fork_prefix = f"Fork of {original.title or 'Untitled'}"

    branches = (
        db_session.query(ChatThread)
        .filter(
            ChatThread.user_id == user_id,
            ChatThread.title.like(f"{fork_prefix}%"),
            ChatThread.is_active == True,
            ChatThread.thread_id != thread_id,
        )
        .order_by(ChatThread.created_at.desc())
        .all()
    )

    return [
        {
            "thread_id": b.thread_id,
            "title": b.title,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in branches
    ]
