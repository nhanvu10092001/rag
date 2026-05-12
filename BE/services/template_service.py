"""INT-1: Template CRUD service — create, list, search, update, delete prompt templates."""

from typing import List, Optional
from sqlalchemy.orm import Session

from models.prompt_template import PromptTemplate
from logs import logger


class TemplateService:
    """Business logic for prompt template management."""

    VALID_CATEGORIES = {"coding", "writing", "analysis", "translation", "education", "business"}

    @staticmethod
    def list_templates(
        db: Session,
        user_id: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[PromptTemplate]:
        """List all public templates + user's own private templates."""
        query = db.query(PromptTemplate)

        # Show public templates + user's own
        if user_id:
            query = query.filter(
                (PromptTemplate.is_public == True) | (PromptTemplate.author_id == user_id)
            )
        else:
            query = query.filter(PromptTemplate.is_public == True)

        if category:
            query = query.filter(PromptTemplate.category == category)

        if search:
            pattern = f"%{search}%"
            query = query.filter(
                (PromptTemplate.name.ilike(pattern)) | (PromptTemplate.description.ilike(pattern))
            )

        return query.order_by(PromptTemplate.usage_count.desc(), PromptTemplate.name).all()

    @staticmethod
    def get_template(db: Session, template_id: int) -> Optional[PromptTemplate]:
        """Get a single template by ID."""
        return db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()

    @staticmethod
    def create_template(
        db: Session,
        name: str,
        content: str,
        category: str,
        author_id: str,
        description: Optional[str] = None,
        is_public: bool = True,
    ) -> PromptTemplate:
        """Create a new user template."""
        if category not in TemplateService.VALID_CATEGORIES:
            raise ValueError(f"Invalid category: {category}. Must be one of: {TemplateService.VALID_CATEGORIES}")

        template = PromptTemplate(
            name=name,
            description=description,
            category=category,
            content=content,
            is_public=is_public,
            is_builtin=False,
            author_id=author_id,
        )
        db.add(template)
        db.commit()
        db.refresh(template)
        logger.info(f"Template created: {template.id} '{template.name}' by user {author_id}")
        return template

    @staticmethod
    def update_template(
        db: Session,
        template_id: int,
        user_id: str,
        **kwargs,
    ) -> Optional[PromptTemplate]:
        """Update a template. Only the author can update (not built-in ones)."""
        template = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
        if not template:
            return None
        if template.is_builtin:
            raise ValueError("Cannot edit built-in templates")
        if template.author_id != user_id:
            raise PermissionError("You can only edit your own templates")

        for key, value in kwargs.items():
            if key in ("name", "description", "category", "content", "is_public") and value is not None:
                if key == "category" and value not in TemplateService.VALID_CATEGORIES:
                    raise ValueError(f"Invalid category: {value}")
                setattr(template, key, value)

        db.commit()
        db.refresh(template)
        logger.info(f"Template updated: {template.id} by user {user_id}")
        return template

    @staticmethod
    def delete_template(db: Session, template_id: int, user_id: str) -> bool:
        """Delete a template. Only the author can delete (not built-in ones)."""
        template = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
        if not template:
            return False
        if template.is_builtin:
            raise ValueError("Cannot delete built-in templates")
        if template.author_id != user_id:
            raise PermissionError("You can only delete your own templates")

        db.delete(template)
        db.commit()
        logger.info(f"Template deleted: {template_id} by user {user_id}")
        return True

    @staticmethod
    def increment_usage(db: Session, template_id: int) -> None:
        """Increment the usage counter for a template."""
        template = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
        if template:
            template.usage_count = (template.usage_count or 0) + 1
            db.commit()
