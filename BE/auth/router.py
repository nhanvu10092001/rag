from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from auth import service
from auth.schemas import (
    AccountCreate,
    AccountUpdate,
    AccountChangePassword,
    LoginRequest,
    UserSettingsUpdate,
    ApiKeySetRequest,
    SUPPORTED_PROVIDERS,
)
from auth.utils import gettoken, get_user_from_token
from services.audit_service import log_action as audit_log

from middleware.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["AUTH"])


@router.post("/register")
@limiter.limit("3/minute")
async def register(request_obj: Request, request: AccountCreate, db: Session = Depends(get_db)):
    result = await service.register(request.model_dump(), db)
    audit_log(db, "register", user_id=result.id, username=result.username,
             resource_type="account", resource_id=str(result.id), request=request_obj)
    return result


@router.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, request_body: LoginRequest, db: Session = Depends(get_db)):
    result = await service.login(request_body.model_dump(), db)
    # Log successful login
    user = db.query(service.Account).filter(service.Account.username == request_body.username).first()
    if user:
        audit_log(db, "login", user_id=user.id, username=user.username,
                 resource_type="session", request=request)
    return result


@router.get("/me")
async def get_me(request: Request, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.get_me(token, db)


@router.get("/accounts")
async def list_accounts(request: Request, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.list_accounts(token, db)


@router.get("/accounts/{account_id}")
async def get_account(request: Request, account_id: str, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.get_account(token, account_id, db)


@router.put("/accounts/{account_id}")
async def update_account(request: Request, account_id: str, account_update: AccountUpdate, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.update_account(token, account_id, account_update.model_dump(exclude_unset=True), db)


@router.put("/accounts/{account_id}/change_password")
async def change_password(request: Request, account_id: str, passwords: AccountChangePassword, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.change_password(token, account_id, passwords.model_dump(), db)


@router.delete("/accounts/{account_id}")
async def delete_account(request: Request, account_id: str, db: Session = Depends(get_db)):
    token = gettoken(request)
    return await service.delete_account(token, account_id, db)


# ==================== User Settings (Legacy — backward compat) ===========
@router.get("/settings")
async def get_settings(request: Request, db: Session = Depends(get_db)):
    """Get current user's settings (masked API key)."""
    token = gettoken(request)
    return await service.get_user_settings(token, db)


@router.put("/settings")
async def update_settings(request: Request, settings: UserSettingsUpdate, db: Session = Depends(get_db)):
    """Update current user's settings (OpenAI API key)."""
    token = gettoken(request)
    return await service.update_user_settings(token, settings.model_dump(exclude_unset=True), db)


# ==================== Multi-Provider API Key Management ===================
@router.get("/api-keys")
async def list_api_keys(request: Request, db: Session = Depends(get_db)):
    """List all provider API keys for the current user (masked)."""
    token = gettoken(request)
    user = get_user_from_token(token, db)
    keys = service.list_user_api_keys(user.id, db)
    return {"keys": keys}


@router.put("/api-keys/{provider}")
async def set_api_key(
    provider: str,
    body: ApiKeySetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Set or update an API key for a specific provider."""
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported provider '{provider}'. Supported: {', '.join(SUPPORTED_PROVIDERS)}",
        )
    token = gettoken(request)
    user = get_user_from_token(token, db)
    return service.set_user_api_key(user.id, provider, body.api_key, db)


@router.delete("/api-keys/{provider}")
async def remove_api_key(
    provider: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Remove the API key for a specific provider."""
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported provider '{provider}'.",
        )
    token = gettoken(request)
    user = get_user_from_token(token, db)
    removed = service.remove_user_api_key(user.id, provider, db)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No API key found for provider '{provider}'.",
        )
    return {"message": f"API key for {provider} removed successfully"}
