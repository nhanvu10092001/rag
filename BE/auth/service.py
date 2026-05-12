from typing import List
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models.accounts import Account
from auth.utils import hash_password, verify_password, create_access_token, get_user_from_token


async def register(data: dict, db: Session):
    """Tạo tài khoản mới."""
    if db.query(Account).filter(Account.username == data["username"]).first():
        raise HTTPException(status_code=400, detail="Username already registered")
    if db.query(Account).filter(Account.email == data["email"]).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    new_account = Account(
        username=data["username"],
        email=data["email"],
        hashed_password=hash_password(data["password"]),
        full_name=data.get("full_name"),
    )
    db.add(new_account)
    db.commit()
    db.refresh(new_account)
    return new_account


async def login(data: dict, db: Session):
    """Đăng nhập và trả về JWT access token."""
    user = db.query(Account).filter(Account.username == data["username"]).first()
    if not user or not verify_password(data["password"], user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


async def get_me(token: str, db: Session):
    """Lấy thông tin user đang đăng nhập."""
    user = get_user_from_token(token, db)
    return user


async def list_accounts(token: str, db: Session):
    """Lấy danh sách tất cả accounts."""
    get_user_from_token(token, db)  # Verify token
    return db.query(Account).all()


async def get_account(token: str, account_id: str, db: Session):
    """Lấy thông tin account theo ID."""
    get_user_from_token(token, db)
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


async def update_account(token: str, account_id: str, data: dict, db: Session):
    """Cập nhật thông tin account."""
    current_user = get_user_from_token(token, db)
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if current_user.id != account.id and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not authorized to update this account")

    for key, value in data.items():
        if value is not None:
            setattr(account, key, value)

    db.commit()
    db.refresh(account)
    return account


async def change_password(token: str, account_id: str, data: dict, db: Session):
    """Đổi mật khẩu."""
    current_user = get_user_from_token(token, db)
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if current_user.id != account.id and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not authorized")

    if not verify_password(data["old_password"], account.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect old password")

    account.hashed_password = hash_password(data["new_password"])
    db.commit()
    return {"message": "Password changed successfully"}


async def delete_account(token: str, account_id: str, db: Session):
    """Xoá account."""
    current_user = get_user_from_token(token, db)
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    if current_user.id != account.id and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not authorized to delete this account")

    db.delete(account)
    db.commit()
    return {"message": "Account deleted successfully"}


async def get_user_settings(token: str, db: Session):
    """Lấy settings của user hiện tại."""
    from auth.crypto import mask_api_key, decrypt_api_key

    user = get_user_from_token(token, db)

    if not user.openai_api_key:
        return {"openai_api_key_masked": None, "has_openai_key": False}

    try:
        plain_key = decrypt_api_key(user.openai_api_key)
        masked = mask_api_key(plain_key)
    except Exception:
        masked = "****"

    return {"openai_api_key_masked": masked, "has_openai_key": True}


async def update_user_settings(token: str, data: dict, db: Session):
    """Cập nhật settings của user (encrypt API key trước khi lưu)."""
    from auth.crypto import encrypt_api_key, mask_api_key

    user = get_user_from_token(token, db)

    plain_key = None
    if "openai_api_key" in data and data["openai_api_key"] is not None:
        plain_key = data["openai_api_key"]
        user.openai_api_key = encrypt_api_key(plain_key) if plain_key else None

    db.commit()
    db.refresh(user)

    masked = mask_api_key(plain_key) if plain_key else None
    return {
        "message": "Settings updated successfully",
        "openai_api_key_masked": masked,
        "has_openai_key": bool(user.openai_api_key),
    }


def get_user_openai_key(user_id: int, db: Session) -> str | None:
    """Return the decrypted OpenAI API key for the given user, or None if not set.

    This is a backward-compatible wrapper that delegates to the new
    multi-provider ``get_user_api_key`` function.
    """
    return get_user_api_key(user_id, "openai", db)


# ==================== Multi-Provider API Key Management ====================

PROVIDER_DISPLAY_NAMES = {
    "openai": "OpenAI",
    "google": "Google (Gemini)",
    "anthropic": "Anthropic (Claude)",
    "qwen": "Alibaba (Qwen)",
}


def set_user_api_key(user_id: int, provider: str, plain_key: str, db: Session) -> dict:
    """Encrypt and upsert an API key for the given provider."""
    from auth.crypto import encrypt_api_key, mask_api_key
    from models.user_api_key import UserApiKey

    encrypted = encrypt_api_key(plain_key)
    existing = (
        db.query(UserApiKey)
        .filter(UserApiKey.user_id == user_id, UserApiKey.provider == provider)
        .first()
    )

    if existing:
        existing.encrypted_key = encrypted
        existing.is_active = True
    else:
        existing = UserApiKey(
            user_id=user_id,
            provider=provider,
            encrypted_key=encrypted,
            is_active=True,
        )
        db.add(existing)

    # Also keep legacy openai_api_key field in sync
    if provider == "openai":
        user = db.query(Account).filter(Account.id == user_id).first()
        if user:
            user.openai_api_key = encrypted

    db.commit()
    return {
        "provider": provider,
        "provider_name": PROVIDER_DISPLAY_NAMES.get(provider, provider),
        "masked_key": mask_api_key(plain_key),
        "has_key": True,
        "is_active": True,
    }


def get_user_api_key(user_id: int, provider: str, db: Session) -> str | None:
    """Return the decrypted API key for the given user and provider, or None."""
    from auth.crypto import decrypt_api_key
    from models.user_api_key import UserApiKey

    record = (
        db.query(UserApiKey)
        .filter(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == provider,
            UserApiKey.is_active == True,
        )
        .first()
    )
    if not record:
        # Fallback: check legacy openai_api_key on accounts table
        if provider == "openai":
            user = db.query(Account).filter(Account.id == user_id).first()
            if user and user.openai_api_key:
                try:
                    return decrypt_api_key(user.openai_api_key)
                except Exception:
                    return None
        return None
    try:
        return decrypt_api_key(record.encrypted_key)
    except Exception:
        return None


def list_user_api_keys(user_id: int, db: Session) -> list[dict]:
    """Return a list of all providers with key status for the given user."""
    from auth.crypto import decrypt_api_key, mask_api_key
    from models.user_api_key import UserApiKey
    from auth.schemas import SUPPORTED_PROVIDERS

    user_keys = {
        row.provider: row
        for row in db.query(UserApiKey)
        .filter(UserApiKey.user_id == user_id)
        .all()
    }

    result = []
    for provider in SUPPORTED_PROVIDERS:
        record = user_keys.get(provider)
        if record and record.encrypted_key:
            try:
                plain = decrypt_api_key(record.encrypted_key)
                masked = mask_api_key(plain)
            except Exception:
                masked = "****"
            result.append({
                "provider": provider,
                "provider_name": PROVIDER_DISPLAY_NAMES.get(provider, provider),
                "masked_key": masked,
                "has_key": True,
                "is_active": record.is_active,
            })
        else:
            result.append({
                "provider": provider,
                "provider_name": PROVIDER_DISPLAY_NAMES.get(provider, provider),
                "masked_key": None,
                "has_key": False,
                "is_active": False,
            })
    return result


def remove_user_api_key(user_id: int, provider: str, db: Session) -> bool:
    """Remove the API key for the given provider. Returns True if a key was removed."""
    from models.user_api_key import UserApiKey

    record = (
        db.query(UserApiKey)
        .filter(UserApiKey.user_id == user_id, UserApiKey.provider == provider)
        .first()
    )
    if not record:
        return False

    db.delete(record)

    # Also clear legacy field
    if provider == "openai":
        user = db.query(Account).filter(Account.id == user_id).first()
        if user:
            user.openai_api_key = None

    db.commit()
    return True
