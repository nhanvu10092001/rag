"""
Admin API Schemas — Request and response models for admin endpoints.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ==================== Request Schemas ====================

class UpdateUserRoleRequest(BaseModel):
    role: str = Field(..., pattern="^(user|admin|superadmin)$")


class UpdateUserStatusRequest(BaseModel):
    is_active: bool


class AuditLogQuery(BaseModel):
    user_id: Optional[int] = None
    action: Optional[str] = None
    resource_type: Optional[str] = None
    limit: int = Field(50, ge=1, le=200)
    offset: int = Field(0, ge=0)


# ==================== Response Schemas ====================

class DashboardStatsResponse(BaseModel):
    total_users: int
    active_users: int
    total_threads: int
    total_messages: int
    total_files: int
    total_api_requests: int
    total_tokens_used: int


class UserListItem(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    is_superuser: bool
    role: str
    created_at: Optional[datetime] = None
    total_threads: int = 0
    total_messages: int = 0
    total_tokens: int = 0


class UsageByModelItem(BaseModel):
    model_id: str
    provider: str
    requests: int
    tokens: int


class DailyUsageItem(BaseModel):
    date: str
    requests: int
    tokens: int


class AuditLogItem(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[dict] = None
    ip_address: Optional[str] = None
    status: str
    created_at: Optional[str] = None
