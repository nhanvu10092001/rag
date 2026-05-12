"""INT-1: Prompt Templates API router."""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from services.template_service import TemplateService
from logs import logger

router = APIRouter(prefix="/chatbot/templates", tags=["Prompt Templates"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class TemplateCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    category: str = Field(..., description="One of: coding, writing, analysis, translation, education, business")
    content: str = Field(..., min_length=1, max_length=5000)
    is_public: bool = Field(True, description="Whether this template is visible to all users")


class TemplateUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = None
    content: Optional[str] = Field(None, min_length=1, max_length=5000)
    is_public: Optional[bool] = None


class TemplateResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: str
    content: str
    is_public: bool
    is_builtin: bool
    author_id: Optional[str]
    usage_count: int

    class Config:
        from_attributes = True


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("", response_model=List[TemplateResponse])
async def list_templates(
    request: Request,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db_session: Session = Depends(get_db),
):
    """List all available templates (public + user's own)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    templates = TemplateService.list_templates(
        db=db_session, user_id=user_id, category=category, search=search
    )
    return [TemplateResponse.model_validate(t) for t in templates]


@router.get("/categories")
async def list_categories():
    """List all valid template categories with descriptions."""
    return [
        {"id": "coding", "label": "💻 Coding", "description": "Code review, debugging, refactoring"},
        {"id": "writing", "label": "✍️ Writing", "description": "Email, report, proposal, blog post"},
        {"id": "analysis", "label": "📊 Analysis", "description": "Data analysis, summarization, comparison"},
        {"id": "translation", "label": "🌐 Translation", "description": "Translate, localize content"},
        {"id": "education", "label": "🎓 Education", "description": "Explain concepts, create quizzes"},
        {"id": "business", "label": "🏢 Business", "description": "Meeting notes, action items, SWOT"},
    ]


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Get a single template by ID."""
    token = gettoken(request)
    get_user_from_token(token, db_session)  # Auth check

    template = TemplateService.get_template(db=db_session, template_id=template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return TemplateResponse.model_validate(template)


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    body: TemplateCreateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Create a new prompt template."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    try:
        template = TemplateService.create_template(
            db=db_session,
            name=body.name,
            content=body.content,
            category=body.category,
            author_id=user_id,
            description=body.description,
            is_public=body.is_public,
        )
        return TemplateResponse.model_validate(template)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: int,
    body: TemplateUpdateRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Update an existing template (author only, not built-in)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    try:
        template = TemplateService.update_template(
            db=db_session,
            template_id=template_id,
            user_id=user_id,
            **body.model_dump(exclude_none=True),
        )
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return TemplateResponse.model_validate(template)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Delete a template (author only, not built-in)."""
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    try:
        deleted = TemplateService.delete_template(db=db_session, template_id=template_id, user_id=user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Template not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/{template_id}/use")
async def use_template(
    template_id: int,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """Apply a template: increment usage count and return the content."""
    token = gettoken(request)
    get_user_from_token(token, db_session)  # Auth check

    template = TemplateService.get_template(db=db_session, template_id=template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    TemplateService.increment_usage(db=db_session, template_id=template_id)

    return {
        "id": template.id,
        "name": template.name,
        "content": template.content,
        "category": template.category,
    }
