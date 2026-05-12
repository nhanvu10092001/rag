"""ENT-7: Webhook management API — CRUD for outgoing webhook endpoints."""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from models.webhook_endpoint import WebhookEndpoint
from logs import logger

import secrets

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class WebhookCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    url: str = Field(..., min_length=1, max_length=500, description="HTTPS endpoint URL")
    events: str = Field("*", description="Comma-separated event list or '*' for all")
    generate_secret: bool = Field(True, description="Auto-generate HMAC signing secret")


class WebhookUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    url: Optional[str] = Field(None, max_length=500)
    events: Optional[str] = None
    is_active: Optional[bool] = None


class WebhookResponse(BaseModel):
    id: int
    name: str
    url: str
    events: str
    is_active: bool
    secret: Optional[str] = None  # Only shown on create
    failure_count: int
    last_triggered_at: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True


SUPPORTED_EVENTS = [
    "indexing.started",
    "indexing.done",
    "indexing.failed",
    "message.new",
    "thread.created",
    "thread.deleted",
    "feedback.submitted",
]


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/events")
async def list_supported_events():
    """List all supported webhook event types."""
    return {
        "events": [
            {"name": "indexing.started", "description": "File indexing started"},
            {"name": "indexing.done", "description": "File indexing completed successfully"},
            {"name": "indexing.failed", "description": "File indexing failed"},
            {"name": "message.new", "description": "New message in a thread"},
            {"name": "thread.created", "description": "New chat thread created"},
            {"name": "thread.deleted", "description": "Chat thread deleted"},
            {"name": "feedback.submitted", "description": "User submitted message feedback"},
        ]
    }


@router.get("", response_model=List[WebhookResponse])
async def list_webhooks(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """List all webhook endpoints for the current user."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    webhooks = (
        db_session.query(WebhookEndpoint)
        .filter(WebhookEndpoint.user_id == user_id)
        .order_by(WebhookEndpoint.created_at.desc())
        .all()
    )

    return [
        WebhookResponse(
            id=w.id,
            name=w.name,
            url=w.url,
            events=w.events,
            is_active=w.is_active,
            secret=None,  # Don't expose secret in list
            failure_count=w.failure_count or 0,
            last_triggered_at=w.last_triggered_at.isoformat() if w.last_triggered_at else None,
            created_at=w.created_at.isoformat() if w.created_at else "",
        )
        for w in webhooks
    ]


@router.post("", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    body: WebhookCreateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Create a new webhook endpoint."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Generate signing secret
    secret = secrets.token_hex(32) if body.generate_secret else None

    # Validate events
    if body.events != "*":
        for event in body.events.split(","):
            if event.strip() not in SUPPORTED_EVENTS:
                raise HTTPException(status_code=400, detail=f"Unsupported event: {event.strip()}")

    webhook = WebhookEndpoint(
        user_id=user_id,
        name=body.name,
        url=body.url,
        secret=secret,
        events=body.events,
    )
    db_session.add(webhook)
    db_session.commit()
    db_session.refresh(webhook)

    logger.info(f"Webhook created: id={webhook.id}, user={user_id}, url={body.url[:50]}...")

    return WebhookResponse(
        id=webhook.id,
        name=webhook.name,
        url=webhook.url,
        events=webhook.events,
        is_active=webhook.is_active,
        secret=secret,  # Show secret only on creation
        failure_count=0,
        last_triggered_at=None,
        created_at=webhook.created_at.isoformat() if webhook.created_at else "",
    )


@router.put("/{webhook_id}", response_model=WebhookResponse)
async def update_webhook(
    webhook_id: int,
    body: WebhookUpdateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Update a webhook endpoint."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    webhook = (
        db_session.query(WebhookEndpoint)
        .filter(WebhookEndpoint.id == webhook_id, WebhookEndpoint.user_id == user_id)
        .first()
    )
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")

    update_data = body.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(webhook, key, value)

    db_session.commit()
    db_session.refresh(webhook)

    return WebhookResponse(
        id=webhook.id,
        name=webhook.name,
        url=webhook.url,
        events=webhook.events,
        is_active=webhook.is_active,
        secret=None,
        failure_count=webhook.failure_count or 0,
        last_triggered_at=webhook.last_triggered_at.isoformat() if webhook.last_triggered_at else None,
        created_at=webhook.created_at.isoformat() if webhook.created_at else "",
    )


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    webhook_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a webhook endpoint."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    webhook = (
        db_session.query(WebhookEndpoint)
        .filter(WebhookEndpoint.id == webhook_id, WebhookEndpoint.user_id == user_id)
        .first()
    )
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")

    db_session.delete(webhook)
    db_session.commit()


@router.post("/{webhook_id}/test")
async def test_webhook(
    webhook_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Send a test event to a webhook endpoint."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    webhook = (
        db_session.query(WebhookEndpoint)
        .filter(WebhookEndpoint.id == webhook_id, WebhookEndpoint.user_id == user_id)
        .first()
    )
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")

    from services.webhook_service import _send_webhook
    from datetime import datetime

    test_data = {
        "event": "test.ping",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "message": "This is a test webhook from ",
            "webhook_id": webhook.id,
            "webhook_name": webhook.name,
        },
    }

    try:
        await _send_webhook(webhook, test_data, db_session)
        return {"status": "ok", "message": "Test webhook sent successfully"}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Webhook delivery failed: {str(e)[:200]}")
