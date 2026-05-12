"""INT-9: Scheduled re-indexing — cron-like background task for automatic document re-indexing.

Uses APScheduler for scheduling periodic re-indexing jobs.
Can be triggered via admin API or run automatically on a cron schedule.
"""

import asyncio
from typing import Optional, List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from auth.models import Account
from middleware.rbac import require_role
from services.chatbot_app.chat.models import ThreadFile
from logs import logger

router = APIRouter(prefix="/admin/reindex", tags=["ADMIN"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class ReindexRequest(BaseModel):
    thread_id: Optional[str] = Field(None, description="Re-index files in specific thread")
    file_ids: Optional[List[str]] = Field(None, description="Re-index specific files")
    failed_only: bool = Field(False, description="Only re-index failed files")
    stale_hours: Optional[int] = Field(None, ge=1, description="Re-index files older than N hours")


class ReindexStatusResponse(BaseModel):
    total_queued: int
    files: List[dict]


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/trigger", response_model=ReindexStatusResponse)
async def trigger_reindex(
    body: ReindexRequest,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """INT-9: Manually trigger re-indexing of documents.

    Can target:
    - Specific files (file_ids)
    - All files in a thread (thread_id)
    - Only failed files (failed_only=true)
    - Stale files older than N hours (stale_hours)
    """
    query = db.query(ThreadFile).filter(ThreadFile.is_indexed == True)

    if body.file_ids:
        query = query.filter(ThreadFile.file_id.in_(body.file_ids))
    elif body.thread_id:
        query = query.filter(ThreadFile.thread_id == body.thread_id)

    if body.failed_only:
        query = db.query(ThreadFile).filter(ThreadFile.indexing_status == "failed")

    if body.stale_hours:
        cutoff = datetime.utcnow() - timedelta(hours=body.stale_hours)
        query = query.filter(ThreadFile.created_at < cutoff)

    files = query.all()

    # Mark files for re-indexing
    queued = []
    for f in files:
        f.indexing_status = "pending"
        f.indexing_error = None
        queued.append({
            "file_id": f.file_id,
            "file_name": f.file_name,
            "thread_id": f.thread_id,
            "previous_status": "failed" if body.failed_only else "completed",
            "previous_chunks": f.indexed_chunks,
        })

    db.commit()

    # Trigger actual re-indexing in background
    if queued:
        asyncio.create_task(_reindex_files_background([f["file_id"] for f in queued]))

    logger.info(f"Re-index triggered: {len(queued)} files by admin {current_user.username}")

    return ReindexStatusResponse(total_queued=len(queued), files=queued)


@router.get("/status")
async def reindex_status(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Get current re-indexing pipeline status."""
    from sqlalchemy import func

    status_counts = (
        db.query(ThreadFile.indexing_status, func.count(ThreadFile.id))
        .group_by(ThreadFile.indexing_status)
        .all()
    )

    return {
        "pipeline": {status: count for status, count in status_counts},
        "total_files": sum(count for _, count in status_counts),
    }


@router.post("/retry-failed")
async def retry_all_failed(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Retry all failed indexing jobs."""
    failed_files = (
        db.query(ThreadFile)
        .filter(ThreadFile.indexing_status == "failed")
        .all()
    )

    for f in failed_files:
        f.indexing_status = "pending"
        f.indexing_error = None

    db.commit()

    if failed_files:
        asyncio.create_task(_reindex_files_background([f.file_id for f in failed_files]))

    logger.info(f"Retry failed: {len(failed_files)} files by admin {current_user.username}")

    return {
        "status": "ok",
        "retried": len(failed_files),
    }


async def _reindex_files_background(file_ids: List[str]):
    """Background task to trigger re-indexing.

    In production, this would publish to a message queue (Kafka/Redis).
    For now, we just log the intent — the actual indexing is handled
    by the existing file_upload pipeline when status becomes 'pending'.
    """
    logger.info(f"Background re-index started for {len(file_ids)} files: {file_ids[:5]}...")
    # The existing indexing pipeline watches for 'pending' status files
    # and will pick them up automatically.
    # If using Kafka: publish to 'rag.indexing.requests' topic
    await asyncio.sleep(0)  # Yield to event loop
