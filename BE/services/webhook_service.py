"""ENT-7: Webhook dispatch service — send events to registered webhook endpoints."""

import hashlib
import hmac
import json
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from models.webhook_endpoint import WebhookEndpoint
from logs import logger


# Maximum retries for failed webhook deliveries
MAX_RETRIES = 3
TIMEOUT_SECONDS = 10


async def dispatch_webhook_event(
    db: Session,
    user_id: str,
    event_type: str,
    payload: Dict[str, Any],
) -> int:
    """Dispatch an event to all active webhook endpoints for a user.

    Args:
        db: Database session
        user_id: The user whose webhooks to trigger
        event_type: Event name (e.g., 'indexing.done', 'message.new', 'thread.created')
        payload: Event data to send

    Returns:
        Number of webhooks successfully triggered
    """
    endpoints = (
        db.query(WebhookEndpoint)
        .filter(
            WebhookEndpoint.user_id == user_id,
            WebhookEndpoint.is_active == True,
        )
        .all()
    )

    if not endpoints:
        return 0

    success_count = 0
    for endpoint in endpoints:
        # Check if this endpoint is subscribed to this event
        subscribed_events = endpoint.events.split(",") if endpoint.events else ["*"]
        if "*" not in subscribed_events and event_type not in subscribed_events:
            continue

        # Build webhook payload
        webhook_data = {
            "event": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": payload,
        }

        try:
            await _send_webhook(endpoint, webhook_data, db)
            success_count += 1
        except Exception as e:
            logger.warning(f"Webhook delivery failed: endpoint={endpoint.id}, error={e}")

    return success_count


async def _send_webhook(
    endpoint: WebhookEndpoint,
    data: Dict[str, Any],
    db: Session,
) -> None:
    """Send a single webhook request with HMAC signing and retry logic."""
    body = json.dumps(data, default=str)
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Event": data.get("event", "unknown"),
        "X-Webhook-Timestamp": data.get("timestamp", ""),
    }

    # HMAC signature if secret is configured
    if endpoint.secret:
        signature = hmac.new(
            endpoint.secret.encode("utf-8"),
            body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        headers["X-Webhook-Signature"] = f"sha256={signature}"

    for attempt in range(MAX_RETRIES):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                response = await client.post(
                    endpoint.url,
                    content=body,
                    headers=headers,
                )
                response.raise_for_status()

            # Success — update endpoint status
            endpoint.last_triggered_at = datetime.utcnow()
            endpoint.failure_count = 0
            db.commit()

            logger.debug(f"Webhook sent: endpoint={endpoint.id}, event={data.get('event')}, status={response.status_code}")
            return

        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                continue

            # Final failure
            endpoint.failure_count = (endpoint.failure_count or 0) + 1
            # Auto-disable after 10 consecutive failures
            if endpoint.failure_count >= 10:
                endpoint.is_active = False
                logger.warning(f"Webhook endpoint {endpoint.id} auto-disabled after {endpoint.failure_count} failures")
            db.commit()
            raise
