"""
Notification models — Pydantic schemas.
"""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


NotificationType = Literal[
    "publication_new",
    "metrics_updated",
    "registration_approved",
    "registration_rejected",
    "registration_submitted",
    "password_reset",
    "role_changed",
    "account_deactivated",
    "quota_warning",
    "fetch_failed",
    "fetch_complete",
]

NotificationPriority = Literal["info", "success", "warning", "error"]


class NotificationInDB(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    type: NotificationType
    priority: NotificationPriority = "info"
    title: str
    body: str
    link: Optional[str] = None
    meta: dict[str, Any] = Field(default_factory=dict)
    dedup_key: Optional[str] = None

    read: bool = False
    read_at: Optional[datetime] = None

    email_sent: bool = False
    email_sent_at: Optional[datetime] = None

    created_at: datetime
    expires_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}