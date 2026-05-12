"""
RBAC — Role-Based Access Control dependency for FastAPI.

Usage:
    from middleware.rbac import require_role

    @router.get("/admin/dashboard")
    async def admin_dashboard(
        request: Request,
        current_user: Account = Depends(require_role("admin", "superadmin")),
        db: Session = Depends(get_db),
    ):
        ...
"""

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from database import get_db
from auth.utils import gettoken, get_user_from_token
from models.accounts import Account


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Account:
    """FastAPI dependency to get the current authenticated user."""
    token = gettoken(request)
    return get_user_from_token(token, db)


def require_role(*roles: str):
    """Return a FastAPI dependency that checks the current user has one of the given roles.

    Superusers (is_superuser=True) are always allowed regardless of role.
    """

    async def _check(request: Request, db: Session = Depends(get_db)) -> Account:
        token = gettoken(request)
        user = get_user_from_token(token, db)

        # Superusers bypass role checks
        if user.is_superuser:
            return user

        # Check explicit role
        user_role = getattr(user, "role", "user") or "user"
        if user_role in roles:
            return user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions. Required role: {', '.join(roles)}",
        )

    return _check
