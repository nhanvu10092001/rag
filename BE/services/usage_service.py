"""
Usage Service — Track and aggregate LLM token consumption.

Records per-request usage and provides aggregation queries for the
admin dashboard (daily totals, per-user breakdowns, per-model stats).
"""

from datetime import datetime, timedelta, timezone
from typing import Optional, List

from sqlalchemy import desc, func, cast, Date
from sqlalchemy.orm import Session

from models.usage_log import UsageLog
from logs import logger


def log_usage(
    db: Session,
    *,
    user_id: int,
    thread_id: Optional[str] = None,
    model_id: str,
    provider: str,
    tokens_prompt: int = 0,
    tokens_completion: int = 0,
    endpoint: Optional[str] = None,
    duration_ms: Optional[int] = None,
) -> Optional[UsageLog]:
    """Record a single LLM usage event."""
    entry = UsageLog(
        user_id=user_id,
        thread_id=thread_id,
        model_id=model_id,
        provider=provider,
        tokens_prompt=tokens_prompt,
        tokens_completion=tokens_completion,
        tokens_total=tokens_prompt + tokens_completion,
        endpoint=endpoint,
        duration_ms=duration_ms,
    )
    db.add(entry)
    try:
        db.commit()
        db.refresh(entry)
        return entry
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to write usage log: {e}")
        return None


def get_user_usage_summary(
    db: Session,
    user_id: int,
    days: int = 30,
) -> dict:
    """Return aggregated token usage for a specific user over the last N days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    row = (
        db.query(
            func.count(UsageLog.id).label("total_requests"),
            func.coalesce(func.sum(UsageLog.tokens_prompt), 0).label("total_prompt"),
            func.coalesce(func.sum(UsageLog.tokens_completion), 0).label("total_completion"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("total_tokens"),
        )
        .filter(UsageLog.user_id == user_id, UsageLog.created_at >= cutoff)
        .first()
    )

    return {
        "user_id": user_id,
        "period_days": days,
        "total_requests": row.total_requests or 0,
        "total_prompt_tokens": row.total_prompt or 0,
        "total_completion_tokens": row.total_completion or 0,
        "total_tokens": row.total_tokens or 0,
    }


def get_global_usage_summary(db: Session, days: int = 30) -> dict:
    """Return platform-wide aggregated usage over the last N days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    row = (
        db.query(
            func.count(UsageLog.id).label("total_requests"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("total_tokens"),
            func.count(func.distinct(UsageLog.user_id)).label("active_users"),
        )
        .filter(UsageLog.created_at >= cutoff)
        .first()
    )

    return {
        "period_days": days,
        "total_requests": row.total_requests or 0,
        "total_tokens": row.total_tokens or 0,
        "active_users": row.active_users or 0,
    }


def get_usage_by_model(db: Session, days: int = 30) -> List[dict]:
    """Return token usage grouped by model over the last N days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            UsageLog.model_id,
            UsageLog.provider,
            func.count(UsageLog.id).label("requests"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("tokens"),
        )
        .filter(UsageLog.created_at >= cutoff)
        .group_by(UsageLog.model_id, UsageLog.provider)
        .order_by(desc("tokens"))
        .all()
    )

    return [
        {
            "model_id": r.model_id,
            "provider": r.provider,
            "requests": r.requests,
            "tokens": r.tokens,
        }
        for r in rows
    ]


def get_usage_by_provider(db: Session, days: int = 30) -> List[dict]:
    """Return token usage grouped by provider over the last N days (API Key Analytics)."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            UsageLog.provider,
            func.count(UsageLog.id).label("requests"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("tokens"),
        )
        .filter(UsageLog.created_at >= cutoff)
        .group_by(UsageLog.provider)
        .order_by(desc("tokens"))
        .all()
    )

    return [
        {
            "provider": r.provider,
            "requests": r.requests,
            "tokens": r.tokens,
        }
        for r in rows
    ]


def get_daily_usage(db: Session, days: int = 30) -> List[dict]:
    """Return daily token usage for chart display."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            cast(UsageLog.created_at, Date).label("date"),
            func.count(UsageLog.id).label("requests"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("tokens"),
        )
        .filter(UsageLog.created_at >= cutoff)
        .group_by("date")
        .order_by("date")
        .all()
    )

    return [
        {
            "date": r.date.isoformat() if r.date else None,
            "requests": r.requests,
            "tokens": r.tokens,
        }
        for r in rows
    ]


def get_top_users(db: Session, days: int = 30, limit: int = 10) -> List[dict]:
    """Return top users by token consumption."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            UsageLog.user_id,
            func.count(UsageLog.id).label("requests"),
            func.coalesce(func.sum(UsageLog.tokens_total), 0).label("tokens"),
        )
        .filter(UsageLog.created_at >= cutoff)
        .group_by(UsageLog.user_id)
        .order_by(desc("tokens"))
        .limit(limit)
        .all()
    )

    return [
        {
            "user_id": r.user_id,
            "requests": r.requests,
            "tokens": r.tokens,
        }
        for r in rows
    ]
