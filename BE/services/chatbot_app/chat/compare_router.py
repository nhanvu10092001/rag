"""INT-5: Document comparison — compare 2+ uploaded documents using RAG retrieval.

Provides an endpoint that takes two or more file IDs and a comparison query,
retrieves relevant chunks from each document, and returns a structured comparison.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from auth.service import get_user_api_key
from services.chatbot_app.chat.models import ThreadFile
from services.chatbot_app.chat.thread_manager import thread_manager
from services.model_service import get_model_by_id
from logs import logger

router = APIRouter(prefix="/chatbot", tags=["CHATBOT"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class CompareDocumentsRequest(BaseModel):
    thread_id: str = Field(..., description="Thread containing the uploaded files")
    file_ids: List[str] = Field(..., min_length=2, max_length=5, description="File IDs to compare (2-5)")
    query: Optional[str] = Field(
        "Compare these documents and highlight key differences, similarities, and unique points in each.",
        description="Comparison prompt",
    )
    model: Optional[str] = Field("gpt-4o-mini", description="Model to use for comparison")


class DocumentChunk(BaseModel):
    file_name: str
    file_id: str
    relevant_sections: List[str]


class CompareDocumentsResponse(BaseModel):
    documents: List[DocumentChunk]
    comparison_prompt: str
    file_count: int


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/documents/compare", response_model=CompareDocumentsResponse)
async def compare_documents(
    body: CompareDocumentsRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """INT-5: Compare 2+ documents by retrieving relevant chunks from each.

    Returns structured data with relevant sections from each document,
    ready for the frontend to display side-by-side or for the AI to analyze.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Verify thread access
    if not await thread_manager.verify_thread_access(body.thread_id, user_id, db_session):
        raise HTTPException(status_code=403, detail="Thread not found or access denied")

    # Validate file IDs belong to this thread
    files = (
        db_session.query(ThreadFile)
        .filter(
            ThreadFile.thread_id == body.thread_id,
            ThreadFile.file_id.in_(body.file_ids),
            ThreadFile.is_indexed == True,
        )
        .all()
    )

    found_ids = {f.file_id for f in files}
    missing = set(body.file_ids) - found_ids
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"Files not found or not indexed: {', '.join(missing)}",
        )

    if len(files) < 2:
        raise HTTPException(status_code=400, detail="At least 2 indexed files required for comparison")

    # Retrieve relevant chunks from RAG for each file
    documents = []
    try:
        from llm_utils_rag import RAGPlugin
        from rag_config import llm_utils_rag_config

        # Resolve API key for embeddings
        model_info = get_model_by_id(body.model, db_session)
        provider = model_info["provider"] if model_info else "openai"
        from .llm_factory import KEYLESS_PROVIDERS
        if provider in KEYLESS_PROVIDERS:
            api_key = ""
        else:
            api_key = get_user_api_key(current_user.id, provider, db_session) or ""

        import copy
        config = copy.deepcopy(llm_utils_rag_config)
        if api_key:
            config["embedding"]["api_key"] = api_key

        rag = RAGPlugin(config)
        collection_name = body.thread_id

        for file in files:
            try:
                # Query RAG for this specific file's content
                file_query = f"{body.query} Focus on content from file: {file.file_name}"
                results = rag.query(
                    query=file_query,
                    collection_name=collection_name,
                    top_k=5,
                )
                sections = []
                if results and hasattr(results, "source_documents"):
                    for doc in results.source_documents:
                        # Filter for chunks from this specific file
                        source = doc.metadata.get("source", "")
                        if file.file_name in source or not source:
                            sections.append(doc.page_content[:500])
                elif isinstance(results, list):
                    sections = [str(r)[:500] for r in results[:5]]

                documents.append(DocumentChunk(
                    file_name=file.file_name,
                    file_id=file.file_id,
                    relevant_sections=sections if sections else [f"Content from {file.file_name}"],
                ))
            except Exception as e:
                logger.warning(f"Failed to retrieve from file {file.file_name}: {e}")
                documents.append(DocumentChunk(
                    file_name=file.file_name,
                    file_id=file.file_id,
                    relevant_sections=[f"Unable to retrieve content: {str(e)[:200]}"],
                ))

    except ImportError:
        # RAG package not available — return file metadata only
        logger.warning("llm_utils_rag not available for document comparison")
        for file in files:
            documents.append(DocumentChunk(
                file_name=file.file_name,
                file_id=file.file_id,
                relevant_sections=[
                    f"File: {file.file_name}",
                    f"Type: {file.file_type}",
                    f"Indexed chunks: {file.indexed_chunks}",
                ],
            ))

    logger.info(f"Document comparison: {len(files)} files in thread {body.thread_id} by user {user_id}")

    return CompareDocumentsResponse(
        documents=documents,
        comparison_prompt=body.query,
        file_count=len(documents),
    )
