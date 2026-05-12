"""RT-4: Notification API router — in-app notification center."""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from services.notification_service import NotificationService
from logs import logger

router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    category: str
    is_read: bool
    action_url: Optional[str] = None
    icon: Optional[str] = None
    created_at: str  # ISO format

    class Config:
        from_attributes = True


class NotificationCountResponse(BaseModel):
    unread_count: int


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    request: Request,
    unread_only: bool = False,
    limit: int = 50,
    db_session: Session = Depends(get_db),
):
    """List notifications for the current user."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    notifications = NotificationService.list_for_user(
        db=db_session, user_id=user_id, unread_only=unread_only, limit=limit
    )
    return [
        NotificationResponse(
            id=n.id,
            title=n.title,
            message=n.message,
            category=n.category,
            is_read=n.is_read,
            action_url=n.action_url,
            icon=n.icon,
            created_at=n.created_at.isoformat() if n.created_at else "",
        )
        for n in notifications
    ]


@router.get("/count", response_model=NotificationCountResponse)
async def unread_count(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Get the unread notification count for badge display."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    count = NotificationService.unread_count(db=db_session, user_id=user_id)
    return NotificationCountResponse(unread_count=count)


@router.patch("/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Mark a single notification as read."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    success = NotificationService.mark_read(db=db_session, notification_id=notification_id, user_id=user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"status": "ok"}


@router.patch("/read-all")
async def mark_all_read(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Mark all notifications as read."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    count = NotificationService.mark_all_read(db=db_session, user_id=user_id)
    return {"status": "ok", "marked": count}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a single notification."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    success = NotificationService.delete_notification(db=db_session, notification_id=notification_id, user_id=user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_all_notifications(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Clear all notifications for the current user."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    NotificationService.clear_all(db=db_session, user_id=user_id)
