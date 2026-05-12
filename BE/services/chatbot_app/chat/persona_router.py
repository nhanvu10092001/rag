"""INT-2: Chat Personas API router — pre-configured AI personalities."""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from models.chat_persona import ChatPersona
from logs import logger

router = APIRouter(prefix="/chatbot/personas", tags=["Chat Personas"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class PersonaCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    avatar_emoji: str = Field("🤖", max_length=10)
    system_prompt: str = Field(..., min_length=1, max_length=5000)
    welcome_message: Optional[str] = Field(None, max_length=1000)
    category: str = Field(..., description="One of: development, creative, business, education, general")
    color: Optional[str] = Field(None, max_length=7, description="Hex color e.g. #6366F1")
    is_public: bool = True


class PersonaUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    avatar_emoji: Optional[str] = Field(None, max_length=10)
    system_prompt: Optional[str] = Field(None, min_length=1, max_length=5000)
    welcome_message: Optional[str] = Field(None, max_length=1000)
    category: Optional[str] = None
    color: Optional[str] = Field(None, max_length=7)
    is_public: Optional[bool] = None


class PersonaResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    avatar_emoji: str
    system_prompt: str
    welcome_message: Optional[str]
    category: str
    is_public: bool
    is_builtin: bool
    author_id: Optional[str]
    usage_count: int
    color: Optional[str]

    class Config:
        from_attributes = True


VALID_CATEGORIES = {"development", "creative", "business", "education", "general"}


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("", response_model=List[PersonaResponse])
async def list_personas(
    request: Request,
    category: Optional[str] = None,
    db_session: Session = Depends(get_db),
):
    """List all available personas (public + user's own)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    query = db_session.query(ChatPersona).filter(
        (ChatPersona.is_public == True) | (ChatPersona.author_id == user_id)
    )
    if category:
        query = query.filter(ChatPersona.category == category)

    personas = query.order_by(ChatPersona.usage_count.desc(), ChatPersona.name).all()
    return [PersonaResponse.model_validate(p) for p in personas]


@router.get("/categories")
async def list_persona_categories():
    """List all valid persona categories."""
    return [
        {"id": "development", "label": "💻 Development", "description": "Coding, debugging, architecture"},
        {"id": "creative", "label": "🎨 Creative", "description": "Writing, brainstorming, design"},
        {"id": "business", "label": "📈 Business", "description": "Strategy, analysis, planning"},
        {"id": "education", "label": "🎓 Education", "description": "Teaching, tutoring, explanation"},
        {"id": "general", "label": "🌐 General", "description": "General-purpose assistants"},
    ]


@router.get("/{persona_id}", response_model=PersonaResponse)
async def get_persona(
    persona_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Get a single persona by ID."""
    token = gettoken(request)
    get_user_from_token(token, db_session)

    persona = db_session.query(ChatPersona).filter(ChatPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    return PersonaResponse.model_validate(persona)


@router.post("", response_model=PersonaResponse, status_code=status.HTTP_201_CREATED)
async def create_persona(
    body: PersonaCreateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Create a new custom persona."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    if body.category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {VALID_CATEGORIES}")

    persona = ChatPersona(
        name=body.name,
        description=body.description,
        avatar_emoji=body.avatar_emoji,
        system_prompt=body.system_prompt,
        welcome_message=body.welcome_message,
        category=body.category,
        color=body.color,
        is_public=body.is_public,
        is_builtin=False,
        author_id=user_id,
    )
    db_session.add(persona)
    db_session.commit()
    db_session.refresh(persona)
    logger.info(f"Persona created: {persona.id} '{persona.name}' by user {user_id}")
    return PersonaResponse.model_validate(persona)


@router.put("/{persona_id}", response_model=PersonaResponse)
async def update_persona(
    persona_id: int,
    body: PersonaUpdateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Update an existing persona (author only, not built-in)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    persona = db_session.query(ChatPersona).filter(ChatPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    if persona.is_builtin:
        raise HTTPException(status_code=400, detail="Cannot edit built-in personas")
    if persona.author_id != user_id:
        raise HTTPException(status_code=403, detail="You can only edit your own personas")

    update_data = body.model_dump(exclude_none=True)
    if "category" in update_data and update_data["category"] not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category")

    for key, value in update_data.items():
        setattr(persona, key, value)

    db_session.commit()
    db_session.refresh(persona)
    return PersonaResponse.model_validate(persona)


@router.delete("/{persona_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_persona(
    persona_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a persona (author only, not built-in)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    persona = db_session.query(ChatPersona).filter(ChatPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    if persona.is_builtin:
        raise HTTPException(status_code=400, detail="Cannot delete built-in personas")
    if persona.author_id != user_id:
        raise HTTPException(status_code=403, detail="You can only delete your own personas")

    db_session.delete(persona)
    db_session.commit()


@router.post("/{persona_id}/use")
async def use_persona(
    persona_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Apply persona to current context. Returns system_prompt and welcome_message."""
    token = gettoken(request)
    get_user_from_token(token, db_session)

    persona = db_session.query(ChatPersona).filter(ChatPersona.id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

    persona.usage_count = (persona.usage_count or 0) + 1
    db_session.commit()

    return {
        "id": persona.id,
        "name": persona.name,
        "avatar_emoji": persona.avatar_emoji,
        "system_prompt": persona.system_prompt,
        "welcome_message": persona.welcome_message,
        "color": persona.color,
    }
