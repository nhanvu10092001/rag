"""
Model Registry Service — query and filter AI models from the database.

Provides functions to:
  - List all active models
  - List models available to a specific user (based on their API keys)
  - Validate that a user has access to a specific model
"""

from typing import List, Optional
from sqlalchemy.orm import Session

from models.ai_model import AIModel
from models.user_api_key import UserApiKey

# Providers that do NOT require an API key (local / self-hosted)
KEYLESS_PROVIDERS = {"ollama", "huggingface", "vllm", "lmstudio"}


def list_all_models(db: Session, chat_only: bool = True) -> List[dict]:
    """Return all active models, optionally filtered to chat-capable only."""
    query = db.query(AIModel).filter(AIModel.is_active == True)
    if chat_only:
        query = query.filter(AIModel.is_chat == True)
    models = query.order_by(AIModel.sort_order, AIModel.name).all()
    return [_model_to_dict(m) for m in models]


def list_available_models(user_id: int, db: Session, chat_only: bool = True) -> List[dict]:
    """Return models whose provider the user has an active API key for.

    Models from keyless providers (like Ollama) are always included.
    """
    # Determine which providers the user has keys for
    user_providers = {
        row.provider
        for row in db.query(UserApiKey.provider)
        .filter(UserApiKey.user_id == user_id, UserApiKey.is_active == True)
        .all()
    }
    # Always include keyless providers
    allowed_providers = user_providers | KEYLESS_PROVIDERS

    query = (
        db.query(AIModel)
        .filter(AIModel.is_active == True, AIModel.provider.in_(allowed_providers))
    )
    if chat_only:
        query = query.filter(AIModel.is_chat == True)
    models = query.order_by(AIModel.sort_order, AIModel.name).all()
    return [_model_to_dict(m) for m in models]


def get_model_by_id(model_id: str, db: Session) -> Optional[dict]:
    """Lookup a model by its model_id string."""
    model = db.query(AIModel).filter(AIModel.model_id == model_id).first()
    return _model_to_dict(model) if model else None


def validate_user_model_access(user_id: int, model_id: str, db: Session) -> tuple[bool, Optional[str]]:
    """Check if a user has access to a specific model.

    Returns (is_allowed, provider) — ``provider`` is populated when allowed,
    ``None`` when the model doesn't exist or the user lacks a key.
    """
    model = db.query(AIModel).filter(AIModel.model_id == model_id, AIModel.is_active == True).first()
    if not model:
        return False, None

    if model.provider in KEYLESS_PROVIDERS:
        return True, model.provider

    has_key = (
        db.query(UserApiKey)
        .filter(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == model.provider,
            UserApiKey.is_active == True,
        )
        .first()
    ) is not None

    return has_key, model.provider if has_key else None


def _model_to_dict(model: AIModel) -> dict:
    """Serialise an AIModel row to a plain dict for the API layer."""
    return {
        "id": model.model_id,
        "name": model.name,
        "provider": model.provider,
        "is_vision": model.is_vision,
        "context_window": model.context_window,
        "description": model.description,
    }
