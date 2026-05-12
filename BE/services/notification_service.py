"""RT-4: Notification service — create, list, mark as read, clear."""

from typing import List, Optional
from sqlalchemy.orm import Session

from models.notification import Notification
from logs import logger


class NotificationService:
    """Business logic for managing user notifications."""

    VALID_CATEGORIES = {"system", "indexing", "chat", "admin"}

    @staticmethod
    def create(
        db: Session,
        user_id: str,
        title: str,
        message: str,
        category: str = "system",
        action_url: Optional[str] = None,
        icon: str = "🔔",
    ) -> Notification:
        """Create a new notification for a user."""
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
            action_url=action_url,
            icon=icon,
        )
        db.add(notif)
        db.commit()
        db.refresh(notif)
        logger.debug(f"Notification created: user={user_id}, title='{title}'")
        return notif

    @staticmethod
    def list_for_user(
        db: Session,
        user_id: str,
        unread_only: bool = False,
        limit: int = 50,
    ) -> List[Notification]:
        """List notifications for a user, newest first."""
        query = db.query(Notification).filter(Notification.user_id == user_id)
        if unread_only:
            query = query.filter(Notification.is_read == False)
        return query.order_by(Notification.created_at.desc()).limit(limit).all()

    @staticmethod
    def unread_count(db: Session, user_id: str) -> int:
        """Count unread notifications for a user."""
        return (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.is_read == False)
            .count()
        )

    @staticmethod
    def mark_read(db: Session, notification_id: int, user_id: str) -> bool:
        """Mark a single notification as read."""
        notif = (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .first()
        )
        if not notif:
            return False
        notif.is_read = True
        db.commit()
        return True

    @staticmethod
    def mark_all_read(db: Session, user_id: str) -> int:
        """Mark all notifications as read for a user. Returns count updated."""
        count = (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.is_read == False)
            .update({"is_read": True})
        )
        db.commit()
        return count

    @staticmethod
    def delete_notification(db: Session, notification_id: int, user_id: str) -> bool:
        """Delete a single notification."""
        notif = (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .first()
        )
        if not notif:
            return False
        db.delete(notif)
        db.commit()
        return True

    @staticmethod
    def clear_all(db: Session, user_id: str) -> int:
        """Delete all notifications for a user. Returns count deleted."""
        count = (
            db.query(Notification)
            .filter(Notification.user_id == user_id)
            .delete()
        )
        db.commit()
        return count
