"""
Admin Router — Protected endpoints for platform administration.

All endpoints require ``admin`` or ``superadmin`` role.
Provides: dashboard stats, user management, usage analytics, audit logs.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from auth.models import Account
from middleware.rbac import require_role
from models.ai_model import AIModel
from services.chatbot_app.chat.models import ChatThread, ChatMessage, ThreadFile
from services import audit_service, usage_service
from admin.schemas import (
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
    UpdateModelStatusRequest,
    UpdateModelRequest,
    CreateModelRequest,
)
from logs import logger

router = APIRouter(prefix="/admin", tags=["ADMIN"])


# ==================== Dashboard Stats ====================

@router.get("/dashboard")
async def admin_dashboard(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Return aggregated platform statistics for the admin dashboard."""
    total_users = db.query(func.count(Account.id)).scalar() or 0
    active_users = db.query(func.count(Account.id)).filter(Account.is_active == True).scalar() or 0
    total_threads = db.query(func.count(ChatThread.id)).scalar() or 0
    total_messages = db.query(func.count(ChatMessage.id)).scalar() or 0
    total_files = db.query(func.count(ThreadFile.id)).scalar() or 0

    usage_summary = usage_service.get_global_usage_summary(db, days=30)

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_threads": total_threads,
        "total_messages": total_messages,
        "total_files": total_files,
        "total_api_requests": usage_summary["total_requests"],
        "total_tokens_used": usage_summary["total_tokens"],
        "active_api_users": usage_summary["active_users"],
    }


# ==================== User Management ====================

@router.get("/users")
async def list_users(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query("", max_length=100),
    db: Session = Depends(get_db),
):
    """Return a paginated list of all users with usage summaries."""
    query = db.query(Account)

    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            (Account.username.ilike(search_pattern))
            | (Account.email.ilike(search_pattern))
            | (Account.full_name.ilike(search_pattern))
        )

    total = query.count()
    users = (
        query.order_by(Account.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    result = []
    for u in users:
        # Counts per user
        thread_count = (
            db.query(func.count(ChatThread.id))
            .filter(ChatThread.user_id == str(u.id))
            .scalar() or 0
        )
        message_count = (
            db.query(func.count(ChatMessage.id))
            .join(ChatThread, ChatMessage.thread_id == ChatThread.thread_id)
            .filter(ChatThread.user_id == str(u.id))
            .scalar() or 0
        )
        usage = usage_service.get_user_usage_summary(db, u.id, days=30)

        result.append({
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "is_superuser": u.is_superuser,
            "role": getattr(u, "role", "user") or "user",
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "total_threads": thread_count,
            "total_messages": message_count,
            "total_tokens": usage["total_tokens"],
            "total_requests": usage["total_requests"],
        })

    return {
        "users": result,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    body: UpdateUserRoleRequest,
    request: Request,
    current_user: Account = Depends(require_role("superadmin")),
    db: Session = Depends(get_db),
):
    """Change a user's role. Only superadmins can do this."""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot change your own role")

    old_role = getattr(user, "role", "user")
    user.role = body.role
    # Sync is_superuser flag
    user.is_superuser = body.role == "superadmin"
    db.commit()

    # Audit log
    audit_service.log_action(
        db,
        "change_user_role",
        user_id=current_user.id,
        username=current_user.username,
        resource_type="account",
        resource_id=str(user_id),
        details={"old_role": old_role, "new_role": body.role, "target_user": user.username},
        request=request,
    )

    return {"message": f"Role updated to '{body.role}'", "user_id": user_id}


@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: int,
    body: UpdateUserStatusRequest,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Activate or deactivate a user account."""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot change your own status")

    user.is_active = body.is_active
    db.commit()

    audit_service.log_action(
        db,
        "change_user_status",
        user_id=current_user.id,
        username=current_user.username,
        resource_type="account",
        resource_id=str(user_id),
        details={"is_active": body.is_active, "target_user": user.username},
        request=request,
    )

    status_text = "activated" if body.is_active else "deactivated"
    return {"message": f"User {status_text}", "user_id": user_id}


# ==================== Usage Analytics ====================

@router.get("/usage")
async def get_usage_stats(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return aggregated usage statistics."""
    return {
        "summary": usage_service.get_global_usage_summary(db, days=days),
        "by_model": usage_service.get_usage_by_model(db, days=days),
        "daily": usage_service.get_daily_usage(db, days=days),
        "top_users": usage_service.get_top_users(db, days=days),
    }


@router.get("/api-key-analytics")
async def get_api_key_analytics(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return API key usage analytics grouped by provider."""
    return {
        "by_provider": usage_service.get_usage_by_provider(db, days=days),
    }


@router.get("/usage/{user_id}")
async def get_user_usage(
    user_id: int,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return per-user usage breakdown."""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        },
        "usage": usage_service.get_user_usage_summary(db, user_id, days=days),
    }


# ==================== Audit Logs ====================

@router.get("/audit-logs")
async def get_audit_logs(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    user_id: int = Query(None),
    action: str = Query(None),
    resource_type: str = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Return paginated audit logs with optional filters."""
    logs, total = audit_service.get_audit_logs(
        db,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        limit=limit,
        offset=offset,
    )

    return {
        "logs": logs,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/audit-logs/summary")
async def get_audit_summary(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return action type counts for the last N days."""
    return {"summary": audit_service.get_action_summary(db, days=days)}


# ==================== AI Model Management ====================

@router.get("/models")
async def list_all_models(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """List all AI models (including inactive ones) for admin management."""
    models = db.query(AIModel).order_by(AIModel.sort_order, AIModel.name).all()
    return {
        "models": [
            {
                "id": m.id,
                "model_id": m.model_id,
                "name": m.name,
                "provider": m.provider,
                "is_active": m.is_active,
                "is_chat": m.is_chat,
                "is_vision": m.is_vision,
                "context_window": m.context_window,
                "description": m.description,
                "sort_order": m.sort_order,
            }
            for m in models
        ],
        "total": len(models),
    }


@router.patch("/models/{model_id}/status")
async def update_model_status(
    model_id: str,
    body: UpdateModelStatusRequest,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Toggle a model's active/inactive status."""
    model = db.query(AIModel).filter(AIModel.model_id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")

    old_status = model.is_active
    model.is_active = body.is_active
    db.commit()

    audit_service.log_action(
        db,
        "change_model_status",
        user_id=current_user.id,
        username=current_user.username,
        resource_type="ai_model",
        resource_id=model_id,
        details={"old_active": old_status, "new_active": body.is_active, "model_name": model.name},
        request=request,
    )

    status_text = "activated" if body.is_active else "deactivated"
    return {"message": f"Model '{model.name}' {status_text}", "model_id": model_id}


@router.patch("/models/{model_id}")
async def update_model(
    model_id: str,
    body: UpdateModelRequest,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Update model details (name, description, sort_order, etc.)."""
    model = db.query(AIModel).filter(AIModel.model_id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")

    changes = {}
    for field in ["name", "description", "is_active", "is_chat", "is_vision", "context_window", "sort_order"]:
        value = getattr(body, field, None)
        if value is not None:
            old = getattr(model, field)
            setattr(model, field, value)
            changes[field] = {"old": old, "new": value}

    db.commit()

    if changes:
        audit_service.log_action(
            db,
            "update_model",
            user_id=current_user.id,
            username=current_user.username,
            resource_type="ai_model",
            resource_id=model_id,
            details={"changes": changes, "model_name": model.name},
            request=request,
        )

    return {"message": f"Model '{model.name}' updated", "model_id": model_id, "changes": changes}


@router.post("/models", status_code=status.HTTP_201_CREATED)
async def create_model(
    body: CreateModelRequest,
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Create a new AI model entry."""
    # Check for duplicate model_id
    existing = db.query(AIModel).filter(AIModel.model_id == body.model_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Model '{body.model_id}' already exists",
        )

    new_model = AIModel(
        model_id=body.model_id,
        name=body.name,
        provider=body.provider,
        is_active=body.is_active,
        is_chat=body.is_chat,
        is_vision=body.is_vision,
        context_window=body.context_window,
        description=body.description,
        sort_order=body.sort_order,
    )
    db.add(new_model)
    db.commit()
    db.refresh(new_model)

    audit_service.log_action(
        db,
        "create_model",
        user_id=current_user.id,
        username=current_user.username,
        resource_type="ai_model",
        resource_id=body.model_id,
        details={"model_name": body.name, "provider": body.provider},
        request=request,
    )

    return {
        "message": f"Model '{body.name}' created",
        "model": {
            "id": new_model.id,
            "model_id": new_model.model_id,
            "name": new_model.name,
            "provider": new_model.provider,
            "is_active": new_model.is_active,
            "is_chat": new_model.is_chat,
            "is_vision": new_model.is_vision,
            "context_window": new_model.context_window,
            "description": new_model.description,
            "sort_order": new_model.sort_order,
        },
    }


# ==================== INT-10: RAG Analytics Dashboard ====================

@router.get("/rag/stats")
async def rag_overview_stats(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """RAG pipeline overview — indexing counts, chunk totals, error rates."""
    total_files = db.query(func.count(ThreadFile.id)).scalar() or 0
    indexed_files = db.query(func.count(ThreadFile.id)).filter(ThreadFile.is_indexed == True).scalar() or 0
    failed_files = db.query(func.count(ThreadFile.id)).filter(ThreadFile.indexing_status == "failed").scalar() or 0
    pending_files = db.query(func.count(ThreadFile.id)).filter(ThreadFile.indexing_status == "pending").scalar() or 0
    indexing_files = db.query(func.count(ThreadFile.id)).filter(ThreadFile.indexing_status == "indexing").scalar() or 0
    total_chunks = db.query(func.coalesce(func.sum(ThreadFile.indexed_chunks), 0)).scalar()
    avg_chunks = db.query(func.coalesce(func.avg(ThreadFile.indexed_chunks), 0)).filter(ThreadFile.indexed_chunks > 0).scalar()

    # Unique collections (threads with RAG files)
    collections = db.query(func.count(func.distinct(ThreadFile.collection_name))).filter(
        ThreadFile.collection_name.isnot(None)
    ).scalar() or 0

    return {
        "total_files": total_files,
        "indexed_files": indexed_files,
        "failed_files": failed_files,
        "pending_files": pending_files,
        "indexing_files": indexing_files,
        "total_chunks": int(total_chunks),
        "avg_chunks_per_file": round(float(avg_chunks), 1),
        "total_collections": collections,
        "success_rate": round(indexed_files / total_files * 100, 1) if total_files > 0 else 0,
        "error_rate": round(failed_files / total_files * 100, 1) if total_files > 0 else 0,
    }


@router.get("/rag/chunks")
async def rag_chunk_distribution(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    db: Session = Depends(get_db),
):
    """Chunk distribution per file type and collection."""
    from sqlalchemy import case

    # By file type
    by_type = (
        db.query(
            ThreadFile.file_type,
            func.count(ThreadFile.id).label("file_count"),
            func.coalesce(func.sum(ThreadFile.indexed_chunks), 0).label("total_chunks"),
            func.coalesce(func.avg(ThreadFile.indexed_chunks), 0).label("avg_chunks"),
        )
        .filter(ThreadFile.is_indexed == True)
        .group_by(ThreadFile.file_type)
        .order_by(func.sum(ThreadFile.indexed_chunks).desc())
        .all()
    )

    # Top collections by chunk count
    top_collections = (
        db.query(
            ThreadFile.collection_name,
            func.count(ThreadFile.id).label("file_count"),
            func.coalesce(func.sum(ThreadFile.indexed_chunks), 0).label("total_chunks"),
        )
        .filter(ThreadFile.collection_name.isnot(None), ThreadFile.is_indexed == True)
        .group_by(ThreadFile.collection_name)
        .order_by(func.sum(ThreadFile.indexed_chunks).desc())
        .limit(20)
        .all()
    )

    return {
        "by_file_type": [
            {
                "file_type": row.file_type,
                "file_count": row.file_count,
                "total_chunks": int(row.total_chunks),
                "avg_chunks": round(float(row.avg_chunks), 1),
            }
            for row in by_type
        ],
        "top_collections": [
            {
                "collection_name": row.collection_name,
                "file_count": row.file_count,
                "total_chunks": int(row.total_chunks),
            }
            for row in top_collections
        ],
    }


@router.get("/rag/files")
async def rag_recent_files(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    limit: int = Query(50, ge=1, le=200),
    status_filter: str = Query(None, description="Filter by indexing_status: pending, indexing, completed, failed"),
    db: Session = Depends(get_db),
):
    """Recent RAG files with indexing status — for monitoring the pipeline."""
    query = db.query(ThreadFile).order_by(ThreadFile.created_at.desc())

    if status_filter:
        query = query.filter(ThreadFile.indexing_status == status_filter)

    files = query.limit(limit).all()

    return {
        "files": [
            {
                "id": f.id,
                "thread_id": f.thread_id,
                "file_name": f.file_name,
                "file_type": f.file_type,
                "indexing_status": f.indexing_status,
                "indexed_chunks": f.indexed_chunks,
                "indexing_error": f.indexing_error[:200] if f.indexing_error else None,
                "collection_name": f.collection_name,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in files
        ],
        "total": len(files),
    }


@router.get("/rag/errors")
async def rag_indexing_errors(
    request: Request,
    current_user: Account = Depends(require_role("admin", "superadmin")),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Recent indexing errors — for debugging failed RAG ingestion."""
    errors = (
        db.query(ThreadFile)
        .filter(ThreadFile.indexing_status == "failed", ThreadFile.indexing_error.isnot(None))
        .order_by(ThreadFile.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "errors": [
            {
                "id": f.id,
                "thread_id": f.thread_id,
                "file_name": f.file_name,
                "file_type": f.file_type,
                "error": f.indexing_error,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in errors
        ],
        "total_errors": len(errors),
    }

