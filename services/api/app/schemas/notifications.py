from datetime import datetime
from pydantic import BaseModel, Field


class NotificationRead(BaseModel):
    notification_ids: list[str] = Field(default_factory=list, max_length=100)


class NotificationItem(BaseModel):
    id: str
    event_type: str
    title: str
    body: str
    payload: dict
    read_at: datetime | None
    created_at: datetime


class NotificationPage(BaseModel):
    items: list[NotificationItem]
    unread_count: int
