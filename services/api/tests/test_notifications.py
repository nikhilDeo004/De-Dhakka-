from unittest.mock import Mock
from uuid import uuid4

from app.models.notification import Notification
from app.modules.notifications.service import notify


def test_notify_adds_notification_for_user():
    db = Mock()
    user_id = uuid4()

    notify(db, user_id, "garage_quote_received", "Quote received", "A garage sent a quote.", {"request_id": "abc"})

    db.add.assert_called_once()
    item = db.add.call_args.args[0]
    assert isinstance(item, Notification)
    assert item.user_id == user_id
    assert item.event_type == "garage_quote_received"
    assert item.payload == {"request_id": "abc"}


def test_notify_skips_missing_recipient():
    db = Mock()

    notify(db, None, "test_event", "Title", "Body")

    db.add.assert_not_called()
