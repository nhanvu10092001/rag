from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


from pydantic import BaseModel, Field, validator

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    thread_id: Optional[str] = None
    model: Optional[str] = Field(None, description="LLM model to use (e.g. gpt-4o, gpt-4o-mini)")
    use_multi_agent: Optional[bool] = Field(False, description="AI-2: Enable multi-agent workflow (planner → executor → reviewer)")

    @validator('message')
    def message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()


class StreamChunk(BaseModel):
    type: str  # "content", "end", "error"
    content: str
    thread_id: str
    metadata: Optional[Dict[str, Any]] = None


class CreateThreadRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    team_id: Optional[int] = Field(None, description="Optional team ID for shared workspace")
    system_prompt: Optional[str] = Field(None, max_length=2000, description="Custom system prompt for AI behavior in this thread")

class UpdateThreadRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    system_prompt: Optional[str] = Field(None, max_length=2000, description="Custom system prompt for AI behavior")

    @validator('title', pre=True, always=False)
    def title_not_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Title cannot be empty or whitespace only')
        return v.strip() if v else v

class ThreadResponse(BaseModel):
    thread_id: str
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    conversation_summary: Optional[str] = None
    created_at: datetime
    message_count: int


class ChatMessageHistory(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    metadata: Optional[Dict[str, Any]] = None
    feedback: Optional[Dict[str, Any]] = None  # RT-5: {rating, feedback_text} if exists


class MessageSearchResponse(BaseModel):
    id: int
    thread_id: str
    thread_title: Optional[str] = None
    role: str
    content: str
    created_at: datetime


# ── RT-5: Chat Feedback Schemas ──────────────────────────────────────────────

class FeedbackRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="1 = thumbs down, 5 = thumbs up")
    feedback_text: Optional[str] = Field(None, max_length=2000, description="Optional written feedback")

class FeedbackResponse(BaseModel):
    id: int
    message_id: int
    rating: int
    feedback_text: Optional[str] = None
    created_at: datetime

