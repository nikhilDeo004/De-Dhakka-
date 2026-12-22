import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notifications import NotificationPage, NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


def notification_data(item: Notification) -> dict:
    return {
        "id": str(item.id),
        "event_type": item.event_type,
        "title": item.title,
        "body": item.body,
        "payload": item.payload or {},
        "read_at": item.read_at,
        "created_at": item.created_at,
    }


@router.get("", response_model=ApiResponse[NotificationPage])
def list_notifications(
    limit: int = Query(default=30, ge=1, le=100),
    before: datetime | None = Query(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    query = select(Notification).where(Notification.user_id == user.id)
    if before is not None:
        query = query.where(Notification.created_at < before)
    items = db.scalars(query.order_by(Notification.created_at.desc()).limit(limit)).all()
    unread = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)
    )) or 0
    return ApiResponse(message="Notifications loaded", data={
        "items": [notification_data(item) for item in items],
        "unread_count": unread,
    })


@router.patch("/read", response_model=ApiResponse[dict])
def mark_notifications_read(
    payload: NotificationRead,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    query = update(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
    if payload.notification_ids:
        try:
            ids = [uuid.UUID(value) for value in payload.notification_ids]
        except ValueError:
            from fastapi import HTTPException
            raise HTTPException(status_code=422, detail="Invalid notification ID")
        query = query.where(Notification.id.in_(ids))
    result = db.execute(query.values(read_at=now))
    db.commit()
    return ApiResponse(message="Notifications marked as read", data={"updated": result.rowcount or 0})
