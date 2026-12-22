import uuid

from sqlalchemy.orm import Session

from app.models.notification import Notification


def notify(db: Session, user_id: uuid.UUID | None, event_type: str, title: str, body: str, payload: dict | None = None) -> None:
    if user_id is None:
        return
    db.add(Notification(
        user_id=user_id,
        event_type=event_type,
        title=title,
        body=body,
        payload=payload or {},
    ))
