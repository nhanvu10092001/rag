"""RT-1: WebSocket Chat — bi-directional streaming with cancel support.

Provides a WebSocket endpoint as an alternative to the SSE /chat/stream endpoint.
Supports mid-stream cancellation, heartbeat ping/pong, and falls back gracefully.
"""

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session

from database import get_db, SessionLocal
from auth.utils import get_user_from_token_str
from auth.service import get_user_api_key
from services.model_service import get_model_by_id
from logs import logger

from .agent import chat_agent
from .thread_manager import thread_manager
from models.chat import ThreadFile

router = APIRouter(tags=["CHATBOT"])

# Heartbeat interval (seconds)
HEARTBEAT_INTERVAL = 30


class ConnectionManager:
    def __init__(self):
        # Maps thread_id -> list of connection dicts: {"websocket": WebSocket, "user_id": str, "cancel_event": asyncio.Event}
        self.active_connections: dict[str, list[dict]] = {}

    async def connect(self, websocket: WebSocket, thread_id: str, user_id: str, cancel_event: asyncio.Event):
        await websocket.accept()
        if thread_id not in self.active_connections:
            self.active_connections[thread_id] = []
        self.active_connections[thread_id].append({
            "websocket": websocket,
            "user_id": user_id,
            "cancel_event": cancel_event,
        })
        # Broadcast user joined
        await self.broadcast(thread_id, {
            "type": "system",
            "content": f"User {user_id} joined the thread."
        }, exclude=websocket)

    def disconnect(self, websocket: WebSocket, thread_id: str, user_id: str):
        if thread_id in self.active_connections:
            self.active_connections[thread_id] = [
                conn for conn in self.active_connections[thread_id]
                if conn["websocket"] != websocket
            ]
            if not self.active_connections[thread_id]:
                del self.active_connections[thread_id]
            else:
                # Need an asyncio task for disconnect broadcast since disconnect is sync
                asyncio.create_task(self.broadcast(thread_id, {
                    "type": "system",
                    "content": f"User {user_id} left the thread."
                }))

    async def broadcast(self, thread_id: str, message: dict, exclude: Optional[WebSocket] = None):
        if thread_id in self.active_connections:
            for conn in self.active_connections[thread_id]:
                if exclude and conn["websocket"] == exclude:
                    continue
                try:
                    await conn["websocket"].send_json(message)
                except Exception as e:
                    logger.error(f"Failed to broadcast to {conn['user_id']}: {e}")

    def get_cancel_events(self, thread_id: str) -> list[asyncio.Event]:
        """Get all cancel events for a room."""
        if thread_id in self.active_connections:
            return [c["cancel_event"] for c in self.active_connections[thread_id]]
        return []

    def set_cancel(self, thread_id: str):
        """Trigger cancel for all connections in a thread."""
        for event in self.get_cancel_events(thread_id):
            event.set()

    def clear_cancel(self, thread_id: str):
        """Clear cancel flag for all connections in a thread."""
        for event in self.get_cancel_events(thread_id):
            event.clear()

    def is_cancelled(self, thread_id: str) -> bool:
        """Check if any connection requested cancellation."""
        events = self.get_cancel_events(thread_id)
        return any(e.is_set() for e in events)


manager = ConnectionManager()


def _get_api_key_or_none(user_id: int, provider: str, db: Session) -> str:
    """Return the user's API key for the provider, or empty for keyless providers."""
    from .llm_factory import KEYLESS_PROVIDERS
    if provider in KEYLESS_PROVIDERS:
        return ""
    key = get_user_api_key(user_id, provider, db)
    return key or ""


def _thread_has_indexed_files(thread_id: str, db: Session) -> bool:
    return (
        db.query(ThreadFile)
        .filter(ThreadFile.thread_id == thread_id, ThreadFile.is_indexed == True)
        .first()
    ) is not None


def _get_thread_file_names(thread_id: str, db: Session) -> list[str]:
    files = (
        db.query(ThreadFile.file_name)
        .filter(ThreadFile.thread_id == thread_id, ThreadFile.is_indexed == True)
        .all()
    )
    return [f.file_name for f in files if f.file_name]


@router.websocket("/chatbot/ws/{thread_id}")
async def websocket_chat(websocket: WebSocket, thread_id: str):
    """WebSocket endpoint for bi-directional chat streaming.

    Client sends:
        {"type": "message", "content": "...", "model": "gpt-4o-mini"}
        {"type": "cancel"}  — abort current stream
        {"type": "ping"}    — heartbeat

    Server sends:
        {"type": "content", "content": "..."}
        {"type": "tool_start", "content": "...", "metadata": {...}}
        {"type": "tool_end"}
        {"type": "sources", "metadata": {"sources": [...]}}
        {"type": "end"}
        {"type": "error", "content": "..."}
        {"type": "pong"}
    """
    # ── 1. Auth via query param ──────────────────────────────────────────
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    db = SessionLocal()
    try:
        current_user = get_user_from_token_str(token, db)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        db.close()
        return

    user_id = str(current_user.id)

    # Verify thread access
    if not await thread_manager.verify_thread_access(thread_id, user_id, db):
        await websocket.close(code=4003, reason="Thread access denied")
        db.close()
        return

    # Cancel token for aborting streams
    cancel_event = asyncio.Event()
    
    # Add to room
    await manager.connect(websocket, thread_id, user_id, cancel_event)
    logger.info(f"WebSocket connected: user={user_id}, thread={thread_id}")
    heartbeat_task: Optional[asyncio.Task] = None

    async def heartbeat():
        """Send periodic pings to keep connection alive."""
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                await websocket.send_json({"type": "pong"})
        except Exception:
            pass

    try:
        heartbeat_task = asyncio.create_task(heartbeat())

        while True:
            # Wait for client message
            try:
                raw = await websocket.receive_text()
                data = json.loads(raw)
            except WebSocketDisconnect:
                break
            except (json.JSONDecodeError, Exception) as e:
                await websocket.send_json({"type": "error", "content": f"Invalid message: {e}"})
                continue

            msg_type = data.get("type", "")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            if msg_type == "cancel":
                manager.set_cancel(thread_id)
                await manager.broadcast(thread_id, {"type": "end", "content": "Cancelled"})
                continue

            if msg_type != "message":
                await websocket.send_json({"type": "error", "content": f"Unknown type: {msg_type}"})
                continue

            # ── Handle chat message ──────────────────────────────────
            manager.clear_cancel(thread_id)
            
            # Broadcast the user's message to others in the room
            await manager.broadcast(thread_id, {
                "type": "user_message",
                "content": data.get("content", ""),
                "user_id": user_id,
            }, exclude=websocket)
            message = data.get("content", "").strip()
            model = data.get("model", "gpt-4o-mini")
            use_multi_agent = data.get("use_multi_agent", False)

            if not message:
                await websocket.send_json({"type": "error", "content": "Empty message"})
                continue

            # Resolve provider and API key
            model_info = get_model_by_id(model, db)
            provider = model_info["provider"] if model_info else "openai"
            api_key = _get_api_key_or_none(current_user.id, provider, db)

            if not api_key and provider not in ("ollama", "huggingface", "vllm", "lmstudio"):
                await websocket.send_json({
                    "type": "error",
                    "content": f"API key not configured for {provider}. Set it in Settings → API Keys.",
                })
                continue

            # Check for RAG files
            has_rag_files = _thread_has_indexed_files(thread_id, db)
            uploaded_file_names = _get_thread_file_names(thread_id, db) if has_rag_files else []

            # Get thread context
            system_prompt = await thread_manager.get_thread_system_prompt(thread_id, db)
            conversation_summary = await thread_manager.get_thread_summary(thread_id, db)

            # Save user message
            await thread_manager.add_message(thread_id, "user", message, db)

            # Stream response
            full_response = ""
            try:
                async for event in chat_agent.stream_chat(
                    message=message,
                    thread_id=thread_id,
                    api_key=api_key,
                    provider=provider,
                    model_name=model,
                    has_rag_files=has_rag_files,
                    uploaded_file_names=uploaded_file_names,
                    custom_system_prompt=system_prompt,
                    conversation_summary=conversation_summary,
                    use_multi_agent=use_multi_agent,
                ):
                    # Check for cancel from ANY user in the room
                    if manager.is_cancelled(thread_id):
                        break

                    # Broadcast the chunk to ALL users in the room
                    await manager.broadcast(thread_id, event)

                    if event.get("type") == "content":
                        full_response += event.get("content", "")

                # Send end marker
                if not manager.is_cancelled(thread_id):
                    await manager.broadcast(thread_id, {"type": "end", "content": "", "thread_id": thread_id})

                # Save assistant response
                if full_response:
                    await thread_manager.add_message(thread_id, "assistant", full_response, db)

            except Exception as e:
                logger.error(f"WebSocket stream error: {e}", exc_info=True)
                await manager.broadcast(thread_id, {"type": "error", "content": str(e)})

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: user={user_id}, thread={thread_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
    finally:
        manager.disconnect(websocket, thread_id, user_id)
        if heartbeat_task:
            heartbeat_task.cancel()
        db.close()
        logger.info(f"WebSocket closed: user={user_id}, thread={thread_id}")
