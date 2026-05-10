"""
Audit Service — Centralized audit logging for the  platform.

Provides helpers to record and query user actions. All mutations and
security-sensitive events should call ``log_action()`` to leave an
immutable trail.
"""

import json
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import Request
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from models.audit_log import AuditLog
from logs import logger


def log_action(
    db: Session,
    action: str,
    *,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    status: str = "success",
    request: Optional[Request] = None,
) -> AuditLog:
    """Record an audit log entry.

    If ``request`` is provided, IP and User-Agent are extracted automatically.
    """
    if request:
        ip_address = ip_address or request.client.host if request.client else None
        user_agent = user_agent or request.headers.get("User-Agent", "")[:500]

    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=json.dumps(details, default=str) if details else None,
        ip_address=ip_address,
        user_agent=user_agent,
        status=status,
    )
    db.add(entry)

    try:
        db.commit()
        db.refresh(entry)
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to write audit log: {e}")
        return None

    return entry


def get_audit_logs(
    db: Session,
    *,
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    status_filter: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[List[dict], int]:
    """Query audit logs with optional filters. Returns (rows, total_count)."""
    query = db.query(AuditLog)

    if user_id is not None:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action == action)
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    if status_filter:
        query = query.filter(AuditLog.status == status_filter)

    total = query.count()
    rows = query.order_by(desc(AuditLog.created_at)).offset(offset).limit(limit).all()

    return [_log_to_dict(r) for r in rows], total


def get_action_summary(db: Session, days: int = 30) -> List[dict]:
    """Return a count of each action type over the last N days."""
    cutoff = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    from datetime import timedelta
    cutoff = cutoff - timedelta(days=days)

    rows = (
        db.query(AuditLog.action, func.count(AuditLog.id).label("count"))
        .filter(AuditLog.created_at >= cutoff)
        .group_by(AuditLog.action)
        .order_by(desc("count"))
        .all()
    )
    return [{"action": r.action, "count": r.count} for r in rows]


def _log_to_dict(entry: AuditLog) -> dict:
    return {
        "id": entry.id,
        "user_id": entry.user_id,
        "username": entry.username,
        "action": entry.action,
        "resource_type": entry.resource_type,
        "resource_id": entry.resource_id,
        "details": json.loads(entry.details) if entry.details else None,
        "ip_address": entry.ip_address,
        "status": entry.status,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }
