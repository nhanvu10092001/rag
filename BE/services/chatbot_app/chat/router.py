from fastapi import APIRouter, HTTPException, status, Request, Depends, File, UploadFile, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, AsyncGenerator

from .schemas import (
    ChatRequest,
    StreamChunk,
    CreateThreadRequest,
    UpdateThreadRequest,
    ThreadResponse,
    ChatMessageHistory,
    MessageSearchResponse,
    FeedbackRequest,
    FeedbackResponse,
)
from .agent import chat_agent
from models.chat import ThreadFile, MessageFeedback, ChatMessage
from .thread_manager import thread_manager
from database import get_db
from auth.utils import gettoken, get_user_from_token
from auth.service import get_user_api_key
from services.model_service import list_available_models, get_model_by_id, validate_user_model_access
from misc import s3_client
from const import FS_BUCKET, S3_FILE_ROOT_PATH
from logs import logger

import copy
import json
import uuid
import os
from typing import AsyncGenerator, List

from llm_utils_rag import RAGPlugin
from rag_config import llm_utils_rag_config

from middleware.rate_limit import limiter
from services.usage_service import log_usage
from services.audit_service import log_action as audit_log

router = APIRouter(prefix="/chatbot", tags=["CHATBOT"])

def _make_rag_plugin_for_indexing(api_key: str) -> RAGPlugin:
    """Create a RAGPlugin with the user's API key injected into config.

    Reads the shared rag_config and deep-copies it so per-request keys
    don't leak across users.
    """
    config = copy.deepcopy(llm_utils_rag_config)

    # Inject user API key into LLM and embeddings sections when provider is cloud
    if config.get("llm", {}).get("provider") == "openai":
        config.setdefault("llm", {}).setdefault("openai", {})["openai_api_key"] = api_key
    if config.get("embeddings", {}).get("provider") == "openai":
        config.setdefault("embeddings", {}).setdefault("openai", {})["openai_api_key"] = api_key

    return RAGPlugin(config)


ALLOWED_FILE_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/plain",
    "text/csv",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "audio/mpeg",
    "audio/wav",
    "audio/ogg",
    "audio/mp4",
    "audio/x-m4a",
}


def _thread_has_indexed_files(thread_id: str, db: Session) -> bool:
    """Return True if this thread has at least one RAG-indexed file."""
    return (
        db.query(ThreadFile)
        .filter(
            ThreadFile.thread_id == thread_id,
            ThreadFile.is_indexed == True,
        )
        .first()
    ) is not None


def _get_thread_file_names(thread_id: str, db: Session) -> list[str]:
    """Return list of indexed file names for this thread."""
    files = (
        db.query(ThreadFile.file_name)
        .filter(
            ThreadFile.thread_id == thread_id,
            ThreadFile.is_indexed == True,
        )
        .all()
    )
    return [f.file_name for f in files if f.file_name]


def _get_thread_image_files(thread_id: str, db: Session) -> dict:
    """AI-7: Return {file_name: s3_path} for image files in a thread."""
    IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
    files = (
        db.query(ThreadFile)
        .filter(
            ThreadFile.thread_id == thread_id,
            ThreadFile.file_type.in_(IMAGE_TYPES),
        )
        .all()
    )
    return {f.file_name: f.s3_path for f in files if f.file_name}


def _get_api_key_or_raise(user_id: int, provider: str, db: Session) -> str:
    """Return the user's decrypted API key for the given provider, or raise HTTP 400.

    For keyless providers (ollama, huggingface, vllm, lmstudio) an empty string
    is returned instead of raising — they don't need an API key.
    """
    from .llm_factory import KEYLESS_PROVIDERS

    # Keyless providers don't need a key at all
    if provider in KEYLESS_PROVIDERS:
        return ""

    key = get_user_api_key(user_id, provider, db)
    if not key:
        from auth.service import PROVIDER_DISPLAY_NAMES
        provider_name = PROVIDER_DISPLAY_NAMES.get(provider, provider)
        raise HTTPException(
            status_code=400,
            detail=f"{provider_name} API key not configured. Please set it in Settings → API Keys.",
        )
    return key


@router.get("/models")
async def get_available_models(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Return the list of AI models available to the current user.

    Only models whose provider the user has an active API key for are shown.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    return list_available_models(current_user.id, db_session)


@router.post("/chat/stream")
@limiter.limit("20/minute")
async def stream_chat(
    chat_request: ChatRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Stream chat responses using LangGraph with SSE"""

    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        logger.info(f"Stream chat request from user {user_id}")
        thread_id = chat_request.thread_id

        # If no thread_id provided, create a new thread
        if not thread_id:
            logger.info(f"Creating new thread for user {user_id}")
            thread_id = await thread_manager.create_thread(user_id, db_session)
            logger.info(f"New thread created: {thread_id}")
        else:
            has_access = await thread_manager.verify_thread_access(thread_id, user_id, db_session)
            if not has_access:
                raise HTTPException(status_code=403, detail="Thread access denied")

        # Store user message
        logger.debug(f"Storing user message in thread {thread_id}")
        await thread_manager.add_message(thread_id, "user", chat_request.message, db_session)

        # Resolve model provider and API key
        selected_model = chat_request.model or "gpt-4o-mini"
        model_info = get_model_by_id(selected_model, db_session)
        provider = model_info["provider"] if model_info else "openai"
        api_key = _get_api_key_or_raise(current_user.id, provider, db_session)

        # Check if thread has RAG-indexed files
        has_rag_files = _thread_has_indexed_files(thread_id, db_session)
        uploaded_file_names = _get_thread_file_names(thread_id, db_session) if has_rag_files else []
        custom_system_prompt = await thread_manager.get_thread_system_prompt(thread_id, db_session)

        # AI-3: Load existing conversation summary
        conversation_summary = await thread_manager.get_thread_summary(thread_id, db_session)

        # AI-7: Get image files for vision tool
        image_files = _get_thread_image_files(thread_id, db_session)

        logger.info(f"Thread {thread_id} has_rag_files={has_rag_files}, files={uploaded_file_names}, images={len(image_files)}, model={selected_model}, provider={provider}")

        async def generate_stream() -> AsyncGenerator[str, None]:
            assistant_response = ""
            import time as _time
            _stream_start = _time.monotonic()
            try:
                config = {
                    "configurable": {
                        "thread_id": thread_id,
                        "user_id": user_id,
                    },
                    "run_name": f"chat_{thread_id}",
                }

                # RT-3: Emit typing indicator immediately
                typing_start = StreamChunk(
                    type="typing_start",
                    content="",
                    thread_id=thread_id,
                )
                yield f"data: {typing_start.model_dump_json()}\n\n"

                async for chunk in chat_agent.stream_chat(
                    message=chat_request.message,
                    thread_id=thread_id,
                    api_key=api_key,
                    config=config,
                    has_rag_files=has_rag_files,
                    uploaded_file_names=uploaded_file_names,
                    model_name=selected_model,
                    provider=provider,
                    custom_system_prompt=custom_system_prompt,
                    conversation_summary=conversation_summary,
                    image_files=image_files,
                    use_multi_agent=chat_request.use_multi_agent or False,
                ):
                    if chunk["type"] == "content":
                        assistant_response += chunk["content"]

                    chunk_data = StreamChunk(
                        type=chunk["type"],
                        content=chunk["content"],
                        thread_id=chunk["thread_id"],
                        metadata=chunk.get("metadata"),
                    )

                    sse_data = f"data: {chunk_data.model_dump_json()}\n\n"
                    yield sse_data

                # Store assistant response
                if assistant_response:
                    logger.debug(f"Storing assistant response in thread {thread_id}")
                    from database import SessionLocal
                    store_db = SessionLocal()
                    try:
                        await thread_manager.add_message(
                            thread_id, "assistant", assistant_response, store_db
                        )

                        # AI-3: Trigger conversation summarization if thread is long
                        try:
                            from .models import ChatMessage as CM
                            msg_count = store_db.query(CM).filter(CM.thread_id == thread_id).count()
                            SUMMARY_THRESHOLD = int(os.getenv("SUMMARY_THRESHOLD", "30"))
                            if msg_count > SUMMARY_THRESHOLD:
                                # Get the older messages to summarize
                                older_msgs = (
                                    store_db.query(CM)
                                    .filter(CM.thread_id == thread_id)
                                    .order_by(CM.created_at.asc())
                                    .limit(msg_count - 20)  # keep last 20 un-summarized
                                    .all()
                                )
                                from langchain_core.messages import HumanMessage as HM, AIMessage as AIM
                                lc_msgs = []
                                for m in older_msgs:
                                    if m.role == "user":
                                        lc_msgs.append(HM(content=m.content))
                                    else:
                                        lc_msgs.append(AIM(content=m.content))
                                if lc_msgs:
                                    summary = await chat_agent._summarize_messages(
                                        lc_msgs, api_key, provider, selected_model
                                    )
                                    if summary:
                                        await thread_manager.update_thread_summary(
                                            thread_id, summary, store_db
                                        )
                                        logger.info(f"Conversation summarized for thread {thread_id}")
                        except Exception as sum_err:
                            logger.warning(f"Conversation summarization skipped: {sum_err}")
                    finally:
                        store_db.close()
                    logger.info(f"Chat response completed for user {user_id}, thread {thread_id}")

                    # ADMIN-2: Log usage (estimate tokens from char count)
                    try:
                        from database import SessionLocal as _SL
                        usage_db = _SL()
                        prompt_tokens = len(chat_request.message) // 4  # rough estimate
                        completion_tokens = len(assistant_response) // 4
                        duration_ms = int((_time.monotonic() - _stream_start) * 1000)
                        log_usage(
                            usage_db,
                            user_id=int(user_id),
                            thread_id=thread_id,
                            model_id=selected_model,
                            provider=provider,
                            tokens_prompt=prompt_tokens,
                            tokens_completion=completion_tokens,
                            endpoint="/chatbot/chat/stream",
                            duration_ms=duration_ms,
                        )
                        usage_db.close()
                    except Exception as usage_err:
                        logger.warning(f"Usage logging skipped: {usage_err}")

                # Send end signal
                end_chunk = StreamChunk(
                    type="end", content="", thread_id=thread_id
                )
                yield f"data: {end_chunk.model_dump_json()}\n\n"

            except Exception as e:
                logger.error(f"Error in chat stream for user {user_id}: {e}")
                error_chunk = StreamChunk(
                    type="error",
                    content=f"An error occurred: {str(e)}",
                    thread_id=thread_id,
                )
                yield f"data: {error_chunk.model_dump_json()}\n\n"

        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
            },
        )

    except Exception as e:
        logger.error(f"Chat service error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat service error: {str(e)}",
        )


@router.post("/threads", response_model=dict)
async def create_thread(
    req: CreateThreadRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Create a new chat thread"""
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        thread_id = await thread_manager.create_thread(
            user_id=user_id, 
            db=db_session, 
            title=req.title, 
            system_prompt=req.system_prompt,
            team_id=req.team_id
        )
        return {"thread_id": thread_id, "message": "Thread created successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create thread: {str(e)}",
        )


@router.get("/threads", response_model=List[ThreadResponse])
async def get_user_threads(
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Get all threads for the current user"""
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        return await thread_manager.get_user_threads(user_id, db_session)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch threads: {str(e)}",
        )


@router.get("/messages/search", response_model=List[MessageSearchResponse])
async def search_messages(
    q: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Search messages across all threads for the current user.

    Query Parameters:
        q: The search term (case-insensitive partial match).
    """
    if not q or not q.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query 'q' is required and cannot be empty.",
        )
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        return await thread_manager.search_messages(user_id, q.strip(), db_session)
    except Exception as e:
        logger.error(f"Message search error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )


@router.get("/threads/{thread_id}/messages", response_model=List[ChatMessageHistory])
async def get_thread_messages(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Get all messages in a specific thread"""
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        return await thread_manager.get_thread_messages(thread_id, user_id, db_session)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch messages: {str(e)}",
        )


@router.get("/threads/{thread_id}/export")
async def export_thread(
    thread_id: str,
    request: Request,
    format: str = "json",
    db_session: Session = Depends(get_db),
):
    """Export a thread's chat history as JSON or Markdown.

    Query Parameters:
        format: 'json' (default) or 'markdown'
    """
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        messages = await thread_manager.get_thread_messages(thread_id, user_id, db_session)

        # Get thread title
        from models.chat import ChatThread
        thread = db_session.query(ChatThread).filter(
            ChatThread.thread_id == thread_id,
        ).first()
        title = thread.title if thread else "Untitled"

        if format == "markdown":
            lines = [f"# {title}\n"]
            for msg in messages:
                role_label = "**You**" if msg.role == "user" else "****"
                ts = msg.created_at.strftime("%Y-%m-%d %H:%M") if msg.created_at else ""
                lines.append(f"### {role_label} — {ts}\n\n{msg.content}\n\n---\n")
            content = "\n".join(lines)
            from fastapi.responses import Response
            return Response(
                content=content,
                media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="{thread_id}.md"'},
            )
        else:
            export_data = {
                "thread_id": thread_id,
                "title": title,
                "messages": [
                    {
                        "role": msg.role,
                        "content": msg.content,
                        "created_at": msg.created_at.isoformat() if msg.created_at else None,
                    }
                    for msg in messages
                ],
            }
            from fastapi.responses import JSONResponse
            return JSONResponse(
                content=export_data,
                headers={"Content-Disposition": f'attachment; filename="{thread_id}.json"'},
            )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}",
        )


@router.patch("/threads/{thread_id}")
async def update_thread_settings(
    thread_id: str,
    request: Request,
    req: UpdateThreadRequest,
    db_session: Session = Depends(get_db),
):
    """Update thread settings (title, system_prompt)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Determine which fields to update
    update_kwargs = {}
    if req.title is not None:
        update_kwargs["title"] = req.title
    # system_prompt: None means clear, missing (not in payload) means don't change
    # Pydantic will set it to None if explicitly sent as null
    raw_body = await request.body()
    import json as _json
    try:
        body_dict = _json.loads(raw_body)
    except Exception:
        body_dict = {}

    if "system_prompt" in body_dict:
        update_kwargs["system_prompt"] = req.system_prompt  # could be None (clear) or string
    else:
        update_kwargs["system_prompt"] = ...  # Ellipsis = don't change

    success = await thread_manager.update_thread(
        thread_id, user_id, db_session, **update_kwargs
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Thread not found or access denied",
        )
    return {"message": "Thread updated successfully", "thread_id": thread_id}

@router.delete("/threads/{thread_id}")
async def delete_thread(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a chat thread"""
    try:
        token = gettoken(request)
        current_user = get_user_from_token(token, db_session)
        user_id = str(current_user.id)

        success = await thread_manager.delete_thread(thread_id, user_id, db_session)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Thread not found or access denied",
            )
        return {"message": "Thread deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete thread: {str(e)}",
        )


# ==================== Thread File Upload ====================


@router.post("/threads/{thread_id}/files")
@limiter.limit("10/minute")
async def upload_thread_file(
    thread_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db_session: Session = Depends(get_db),
):
    """Upload a file to a specific thread.

    Steps:
    1. Verify user owns the thread.
    2. Upload raw bytes to S3.
    3. Save `ThreadFile` record to DB with pending status.
    4. Dispatch background task to index the file into RAG.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify thread access
    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Thread not found or access denied",
        )

    from middleware.validators import validate_file_size, validate_file_name_length, validate_content_type

    validate_file_name_length(file.filename)
    
    file_bytes = await file.read()
    validate_file_size(file_bytes, 50 * 1024 * 1024, file.filename)
    validate_content_type(file_bytes, file.content_type, ALLOWED_FILE_TYPES)

    # Resolve API key for RAG indexing based on the configured embedding provider
    from rag_config import llm_utils_rag_config
    embedding_provider = llm_utils_rag_config.get("embeddings", {}).get("provider", "openai")

    try:
        api_key = _get_api_key_or_raise(current_user.id, embedding_provider, db_session)
    except HTTPException:
        api_key = None
        logger.info(
            f"No API key for embedding provider '{embedding_provider}' (user {user_id}) "
            f"— file will be uploaded but RAG indexing skipped."
        )

    file_id = str(uuid.uuid4())
    s3_path = os.path.join("chat_files", thread_id, file_id)

    try:
        # ── 1. Upload to S3 ──────────────────────────────────────────────────
        metadata = {
            "Content-Type": file.content_type or "application/octet-stream",
            "thread_id": thread_id,
            "user_id": user_id,
        }

        import io
        s3_client.upload_fileobj(
            io.BytesIO(file_bytes),
            FS_BUCKET,
            s3_path,
            ExtraArgs={"Metadata": metadata},
        )

        # ── 2. Save to DB ────────────────────────────────────────────────────
        record = ThreadFile(
            thread_id=thread_id,
            user_id=user_id,
            file_id=file_id,
            file_name=file.filename,
            file_type=file.content_type,
            s3_path=s3_path,
            is_indexed=False,
            indexing_status="pending",
            collection_name=thread_id,
        )
        db_session.add(record)
        db_session.commit()
        db_session.refresh(record)

        # ── 3. If no API key available, skip RAG indexing ────────────────
        if api_key is None:
            record.indexing_status = "skipped"
            db_session.commit()
            logger.info(f"File '{file.filename}' uploaded (no API key — indexing skipped).")
            return {
                "file_id": file_id,
                "file_name": file.filename,
                "file_type": file.content_type,
                "thread_id": thread_id,
                "indexing_status": "skipped",
                "message": "File uploaded. RAG indexing skipped (no OpenAI API key).",
            }

        # ── 4. Generate presigned URL ────────────────────────────────────────
        presigned_url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": FS_BUCKET, "Key": s3_path},
            ExpiresIn=3600 * 24,  # 24 h – enough for async indexing
        )

        # ── 5. Dispatch Background Task — uses RAGPlugin directly ─────────
        async def background_index_file(
            file_id: str, presigned_url: str, file_name: str,
            thread_id: str, api_key: str,
        ):
            from database import SessionLocal
            from llm_utils_rag.utils.models import File as FileContext
            from .media_processor import process_media_for_rag

            bg_db = SessionLocal()
            temp_text_file = None
            try:
                bg_record = bg_db.query(ThreadFile).filter(ThreadFile.file_id == file_id).first()
                if not bg_record:
                    return

                bg_record.indexing_status = "indexing"
                bg_db.commit()

                # ── Media pre-processing (images → Vision, audio → Whisper) ──
                target_file_url = presigned_url
                try:
                    temp_text_file = await process_media_for_rag(
                        presigned_url, file_name, api_key or "",
                    )
                    if temp_text_file:
                        target_file_url = temp_text_file
                        logger.info(f"Media '{file_name}' processed into text: {temp_text_file}")
                except Exception as media_err:
                    logger.warning(f"Media processing skipped for '{file_name}': {media_err}")

                # ── Index via RAGPlugin ───────────────────────────────────────
                rag_plugin = _make_rag_plugin_for_indexing(api_key or "")

                file_context = FileContext(
                    documents_path=target_file_url,
                    documents_name=file_name,
                    collection_name=thread_id,
                    metadata={
                        "thread_id": thread_id,
                        "filename": file_name,
                        "vs_id": thread_id,
                    },
                )

                logger.info(f"RAG: indexing '{file_name}' into collection '{thread_id}'")
                rag_result = await rag_plugin.arun({"action": "index", "context": file_context})
                logger.info(
                    f"RAG index result for '{file_name}': "
                    f"status={rag_result.get('status')}, "
                    f"chunks={rag_result.get('indexed_documents', 0)}"
                )

                rag_indexed = rag_result.get("status") == "success"
                indexed_chunks = rag_result.get("indexed_documents", 0)

                if rag_indexed:
                    bg_record.is_indexed = True
                    bg_record.indexing_status = "completed"
                    bg_record.indexed_chunks = indexed_chunks
                    bg_db.commit()
                    logger.info(
                        f"RAG indexed '{file_name}' ({indexed_chunks} chunks) "
                        f"for thread {thread_id}"
                    )
                else:
                    error_msg = rag_result.get('error', 'unknown error')
                    bg_record.indexing_status = "failed"
                    bg_record.indexing_error = error_msg
                    bg_db.commit()
                    logger.warning(
                        f"RAG indexing failed for '{file_name}': {error_msg}"
                    )
            except Exception as e:
                logger.error(f"Error in background indexing for {file_name}: {e}")
                try:
                    bg_record.indexing_status = "failed"
                    bg_record.indexing_error = str(e)
                    bg_db.commit()
                except Exception:
                    pass
            finally:
                # Clean up temporary media text file
                if temp_text_file and os.path.exists(temp_text_file):
                    try:
                        os.remove(temp_text_file)
                    except OSError:
                        pass
                bg_db.close()

        background_tasks.add_task(
            background_index_file,
            file_id=file_id,
            presigned_url=presigned_url,
            file_name=file.filename,
            thread_id=thread_id,
            api_key=api_key or "",
        )

        logger.info(f"File '{file.filename}' uploaded to thread {thread_id} by user {user_id}. Indexing in background.")

        return {
            "file_id": file_id,
            "file_name": file.filename,
            "file_type": file.content_type,
            "thread_id": thread_id,
            "indexing_status": "pending",
            "message": "File uploaded successfully. Processing in background.",
        }

    except Exception as e:
        db_session.rollback()
        logger.error(f"Failed to upload file to thread {thread_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}",
        )


@router.get("/threads/{thread_id}/files")
async def list_thread_files(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """List all files in a specific thread"""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify thread access
    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Thread not found or access denied",
        )

    files = (
        db_session.query(ThreadFile)
        .filter(ThreadFile.thread_id == thread_id)
        .order_by(ThreadFile.created_at.desc())
        .all()
    )

    return [
        {
            "file_id": f.file_id,
            "file_name": f.file_name,
            "file_type": f.file_type,
            "is_indexed": f.is_indexed,
            "indexing_status": f.indexing_status,
            "indexing_error": f.indexing_error,
            "indexed_chunks": f.indexed_chunks,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        }
        for f in files
    ]


@router.get("/threads/{thread_id}/files/{file_id}/download")
async def download_thread_file(
    thread_id: str,
    file_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Generate a presigned download URL for a specific file in a thread."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify thread access
    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Thread not found or access denied",
        )

    file_record = (
        db_session.query(ThreadFile)
        .filter(
            ThreadFile.thread_id == thread_id,
            ThreadFile.file_id == file_id,
        )
        .first()
    )
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    try:
        presigned_url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": FS_BUCKET, "Key": file_record.s3_path},
            ExpiresIn=3600,
        )
        return {
            "download_url": presigned_url,
            "file_name": file_record.file_name,
            "file_type": file_record.file_type,
        }
    except Exception as e:
        logger.error(f"Failed to generate download URL: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate download link",
        )


@router.delete("/threads/{thread_id}/files/{file_id}")
async def delete_thread_file(
    thread_id: str,
    file_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a file from a thread, including its S3 object and RAG vectors."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Thread not found or access denied",
        )

    file_record = (
        db_session.query(ThreadFile)
        .filter(
            ThreadFile.thread_id == thread_id,
            ThreadFile.file_id == file_id,
        )
        .first()
    )
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found",
        )

    try:
        # 1. Delete vectors from RAG if file was indexed
        if file_record.is_indexed:
            try:
                api_key = _get_api_key_or_raise(current_user.id, "openai", db_session)
                from .agent import _make_rag_plugin
                rag_plugin = _make_rag_plugin(api_key)
                await rag_plugin.arun({
                    "action": "delete",
                    "collection_name": thread_id,
                    "unique_filename": file_record.file_name,
                })
                logger.info(f"RAG vectors deleted for file {file_record.file_name} in thread {thread_id}")
            except Exception as e:
                logger.warning(f"Failed to delete RAG vectors for {file_record.file_name}: {e}")

        # 2. Delete from S3
        try:
            s3_client.delete_object(Bucket=FS_BUCKET, Key=file_record.s3_path)
            logger.info(f"S3 object deleted: {file_record.s3_path}")
        except Exception as e:
            logger.warning(f"Failed to delete S3 object {file_record.s3_path}: {e}")

        # 3. Delete DB record
        db_session.delete(file_record)
        db_session.commit()

        return {"message": f"File '{file_record.file_name}' deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        db_session.rollback()
        logger.error(f"Failed to delete file {file_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file: {str(e)}",
        )


@router.get("/chat/health")
async def chatbot_health():
    """Health check for chatbot service"""
    return {
        "status": "healthy",
        "service": " Chatbot",
        "features": ["streaming", "threads", "file_upload", "rag", "evaluation"],
    }


# ==================== AI-4: RAG Evaluation Pipeline ====================

class EvaluateRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=5000)
    answer: str = Field(..., min_length=1, max_length=10000)
    contexts: Optional[List[str]] = Field(None, description="Retrieved context chunks used to generate the answer")
    model: Optional[str] = Field(None, description="Model to use for evaluation")


class BatchEvaluateRequest(BaseModel):
    qa_pairs: List[EvaluateRequest] = Field(..., min_length=1, max_length=50)
    model: Optional[str] = Field(None, description="Model to use for evaluation")


@router.post("/evaluate", deprecated=True)
@limiter.limit("10/minute")
async def evaluate_rag(
    req: EvaluateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """AI-4: Evaluate a single RAG response for relevance, faithfulness, and answer quality."""
    from .rag_evaluator import evaluate_rag_response

    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)

    # Get API key
    eval_model = req.model or "gpt-4o-mini"
    model_info = get_model_by_id(eval_model, db_session)
    provider = model_info["provider"] if model_info else "openai"
    api_key = _get_api_key_or_raise(current_user.id, provider, db_session)

    result = await evaluate_rag_response(
        question=req.question,
        answer=req.answer,
        contexts=req.contexts,
        api_key=api_key,
        provider=provider,
        model_name=eval_model,
    )

    return result


@router.post("/evaluate/batch")
@limiter.limit("5/minute")
async def evaluate_rag_batch(
    req: BatchEvaluateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """AI-4: Batch evaluate multiple RAG responses with aggregate metrics."""
    from .rag_evaluator import batch_evaluate

    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)

    eval_model = req.model or "gpt-4o-mini"
    model_info = get_model_by_id(eval_model, db_session)
    provider = model_info["provider"] if model_info else "openai"
    api_key = _get_api_key_or_raise(current_user.id, provider, db_session)

    qa_pairs = [
        {
            "question": pair.question,
            "answer": pair.answer,
            "contexts": pair.contexts,
        }
        for pair in req.qa_pairs
    ]

    result = await batch_evaluate(
        qa_pairs=qa_pairs,
        api_key=api_key,
        provider=provider,
        model_name=eval_model,
    )

    return result


# ==================== RT-5: Chat Feedback ====================

@router.post("/messages/{message_id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    message_id: int,
    body: FeedbackRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """RT-5: Submit or update feedback (thumbs up/down) for an AI message."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify the message exists and belongs to user's thread
    message = db_session.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    if not await thread_manager.verify_thread_access(message.thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Access denied")

    # Upsert: update existing feedback or create new
    existing = (
        db_session.query(MessageFeedback)
        .filter(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == user_id,
        )
        .first()
    )

    if existing:
        existing.rating = body.rating
        existing.feedback_text = body.feedback_text
        db_session.commit()
        db_session.refresh(existing)
        return FeedbackResponse(
            id=existing.id,
            message_id=existing.message_id,
            rating=existing.rating,
            feedback_text=existing.feedback_text,
            created_at=existing.created_at,
        )

    feedback = MessageFeedback(
        message_id=message_id,
        thread_id=message.thread_id,
        user_id=user_id,
        rating=body.rating,
        feedback_text=body.feedback_text,
    )
    db_session.add(feedback)
    db_session.commit()
    db_session.refresh(feedback)

    logger.info(f"Feedback submitted: message={message_id}, rating={body.rating}, user={user_id}")

    return FeedbackResponse(
        id=feedback.id,
        message_id=feedback.message_id,
        rating=feedback.rating,
        feedback_text=feedback.feedback_text,
        created_at=feedback.created_at,
    )


@router.get("/messages/{message_id}/feedback", response_model=Optional[FeedbackResponse])
async def get_feedback(
    message_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """RT-5: Get the current user's feedback for a specific message."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    feedback = (
        db_session.query(MessageFeedback)
        .filter(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == user_id,
        )
        .first()
    )

    if not feedback:
        return None

    return FeedbackResponse(
        id=feedback.id,
        message_id=feedback.message_id,
        rating=feedback.rating,
        feedback_text=feedback.feedback_text,
        created_at=feedback.created_at,
    )


@router.get("/threads/{thread_id}/feedback-summary")
async def thread_feedback_summary(
    thread_id: str,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """RT-5: Get aggregated feedback stats for a thread."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if not await thread_manager.verify_thread_access(thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Access denied")

    from sqlalchemy import func as sqlfunc
    stats = (
        db_session.query(
            sqlfunc.count(MessageFeedback.id).label("total"),
            sqlfunc.avg(MessageFeedback.rating).label("avg_rating"),
            sqlfunc.count(sqlfunc.nullif(MessageFeedback.rating, 1)).label("positive"),
        )
        .filter(MessageFeedback.thread_id == thread_id)
        .first()
    )

    thumbs_up = (
        db_session.query(sqlfunc.count(MessageFeedback.id))
        .filter(MessageFeedback.thread_id == thread_id, MessageFeedback.rating >= 4)
        .scalar()
    ) or 0

    thumbs_down = (
        db_session.query(sqlfunc.count(MessageFeedback.id))
        .filter(MessageFeedback.thread_id == thread_id, MessageFeedback.rating <= 2)
        .scalar()
    ) or 0

    return {
        "thread_id": thread_id,
        "total_feedback": stats.total or 0,
        "avg_rating": round(float(stats.avg_rating), 2) if stats.avg_rating else None,
        "thumbs_up": thumbs_up,
        "thumbs_down": thumbs_down,
    }
