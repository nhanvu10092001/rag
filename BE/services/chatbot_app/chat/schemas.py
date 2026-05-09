from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


from pydantic import BaseModel, Field, validator

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    thread_id: Optional[str] = None
    model: Optional[str] = Field(None, description="LLM model to use (e.g. gpt-4o, gpt-4o-mini)")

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

class UpdateThreadRequest(BaseModel):
    title: str = Field(..., max_length=200)

    @validator('title')
    def title_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Title cannot be empty or whitespace only')
        return v.strip()

class ThreadResponse(BaseModel):
    thread_id: str
    title: Optional[str] = None
    created_at: datetime
    message_count: int


class ChatMessageHistory(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    metadata: Optional[Dict[str, Any]] = None


class MessageSearchResponse(BaseModel):
    id: int
    thread_id: str
    thread_title: Optional[str] = None
    role: str
    content: str
    created_at: datetime
