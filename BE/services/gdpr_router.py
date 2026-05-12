"""ENT-8: Data export & GDPR compliance — user data export, retention policies, account deletion cascade.

Provides endpoints for users to export their data (GDPR Article 15) and
for admins to manage data retention and handle account deletion cascades.
"""

import json
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from auth.models import Account
from middleware.rbac import require_role
from services.chatbot_app.chat.models import ChatThread, ChatMessage, ThreadFile, MessageFeedback
from logs import logger

router = APIRouter(tags=["Data & Compliance"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class DataExportResponse(BaseModel):
    user_profile: dict
    threads: list
    total_messages: int
    total_files: int
    feedback_entries: int
    export_timestamp: str


class AccountDeletionResponse(BaseModel):
    deleted_threads: int
    deleted_messages: int
    deleted_files: int
    deleted_feedback: int
    account_deleted: bool


# ── User Data Export (GDPR Article 15 — Right of Access) ─────────────────────

@router.get("/auth/my-data", response_model=DataExportResponse)
async def export_my_data(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """ENT-8: Export all personal data for the current user (GDPR compliance).

    Returns a comprehensive JSON export of:
    - User profile
    - All chat threads and messages
    - Uploaded files metadata
    - Feedback entries
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Profile
    profile = {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "full_name": getattr(current_user, "full_name", None),
        "role": getattr(current_user, "role", "user"),
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
    }

    # Threads with messages
    threads_data = []
    threads = (
        db_session.query(ChatThread)
        .filter(ChatThread.user_id == user_id)
        .order_by(ChatThread.created_at.asc())
        .all()
    )

    total_messages = 0
    for thread in threads:
        messages = (
            db_session.query(ChatMessage)
            .filter(ChatMessage.thread_id == thread.thread_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        total_messages += len(messages)

        threads_data.append({
            "thread_id": thread.thread_id,
            "title": thread.title,
            "system_prompt": thread.system_prompt,
            "created_at": thread.created_at.isoformat() if thread.created_at else None,
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat() if m.created_at else None,
                }
                for m in messages
            ],
        })

    # Files
    files = (
        db_session.query(ThreadFile)
        .filter(ThreadFile.user_id == user_id)
        .all()
    )

    # Feedback
    feedback_count = (
        db_session.query(func.count(MessageFeedback.id))
        .filter(MessageFeedback.user_id == user_id)
        .scalar() or 0
    )

    logger.info(f"GDPR data export for user {user_id}: {len(threads)} threads, {total_messages} messages")

    return DataExportResponse(
        user_profile=profile,
        threads=threads_data,
        total_messages=total_messages,
        total_files=len(files),
        feedback_entries=feedback_count,
        export_timestamp=datetime.utcnow().isoformat(),
    )


# ── Account Deletion Cascade (GDPR Article 17 — Right to Erasure) ───────────

@router.delete("/auth/my-account")
async def delete_my_account(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """ENT-8: Delete the current user's account and all associated data.

    Cascades deletion to: threads, messages, files, feedback, API keys.
    This action is IRREVERSIBLE.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Cascade deletion counts
    deleted_feedback = db_session.query(MessageFeedback).filter(MessageFeedback.user_id == user_id).delete()

    # Get thread IDs for this user
    thread_ids = [
        t.thread_id for t in
        db_session.query(ChatThread.thread_id).filter(ChatThread.user_id == user_id).all()
    ]

    deleted_messages = 0
    if thread_ids:
        deleted_messages = (
            db_session.query(ChatMessage)
            .filter(ChatMessage.thread_id.in_(thread_ids))
            .delete(synchronize_session=False)
        )

    deleted_files = db_session.query(ThreadFile).filter(ThreadFile.user_id == user_id).delete()
    deleted_threads = db_session.query(ChatThread).filter(ChatThread.user_id == user_id).delete()

    # Delete API keys
    from models.user_api_key import UserApiKey
    db_session.query(UserApiKey).filter(UserApiKey.user_id == current_user.id).delete()

    # Delete notifications
    from models.notification import Notification
    db_session.query(Notification).filter(Notification.user_id == user_id).delete()

    # Delete webhook endpoints
    from models.webhook_endpoint import WebhookEndpoint
    db_session.query(WebhookEndpoint).filter(WebhookEndpoint.user_id == user_id).delete()

    # Finally, delete the account
    db_session.query(Account).filter(Account.id == current_user.id).delete()
    db_session.commit()

    logger.warning(
        f"GDPR account deletion: user={user_id} ({current_user.username}), "
        f"threads={deleted_threads}, messages={deleted_messages}, files={deleted_files}"
    )

    return AccountDeletionResponse(
        deleted_threads=deleted_threads,
        deleted_messages=deleted_messages,
        deleted_files=deleted_files,
        deleted_feedback=deleted_feedback,
        account_deleted=True,
    )


# ── Admin: Data Retention Policy ─────────────────────────────────────────────

@router.get("/admin/data-retention/stats")
async def data_retention_stats(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Admin stats for data retention — shows data age distribution."""
    from datetime import timedelta

    now = datetime.utcnow()

    def count_older_than(model, date_col, days):
        cutoff = now - timedelta(days=days)
        return db.query(func.count(model.id)).filter(date_col < cutoff).scalar() or 0

    return {
        "threads": {
            "total": db.query(func.count(ChatThread.id)).scalar() or 0,
            "older_than_30d": count_older_than(ChatThread, ChatThread.created_at, 30),
            "older_than_90d": count_older_than(ChatThread, ChatThread.created_at, 90),
            "older_than_180d": count_older_than(ChatThread, ChatThread.created_at, 180),
            "older_than_365d": count_older_than(ChatThread, ChatThread.created_at, 365),
        },
        "messages": {
            "total": db.query(func.count(ChatMessage.id)).scalar() or 0,
            "older_than_90d": count_older_than(ChatMessage, ChatMessage.created_at, 90),
            "older_than_365d": count_older_than(ChatMessage, ChatMessage.created_at, 365),
        },
        "files": {
            "total": db.query(func.count(ThreadFile.id)).scalar() or 0,
            "older_than_90d": count_older_than(ThreadFile, ThreadFile.created_at, 90),
        },
    }
