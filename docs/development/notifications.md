# In-app notifications

De Dhakka stores user-scoped notifications for important Push Help and Garage Help lifecycle changes.

## API

All routes require a valid access token.

- `GET /api/v1/notifications?limit=30` returns the newest notifications and the user's unread count. `limit` is 1–100. An optional ISO-8601 `before` timestamp can be used for older pages.
- `PATCH /api/v1/notifications/read` marks selected IDs as read. Send `{"notification_ids":["uuid"]}`; send an empty list to mark all of the current user's unread notifications as read.

A user can only read or update their own notifications. Notification rows cascade-delete with the owning account.

## Events currently recorded

- Push Help: a helper accepts; the helper marks arrived, in progress or completed; the rider cancels after a helper was assigned.
- Garage Help: a rider sends a request; the garage sends a quote; the rider approves or declines; the garage starts or completes work; the rider cancels.

Events are written in the same database transaction as the request state change, so a failed state change does not leave a misleading notification.

## Frontend behavior

The signed-in experience shows an inbox with unread count, mark-one-read and mark-all-read actions. It polls the API every 15 seconds while the signed-in screen is open. This is foreground polling, not WebSockets, background delivery or push notifications. The user must be online and signed in to see updates. The current implementation does not send SMS, email or mobile push alerts.

Push Help requests are still discovered by helpers through the existing nearby-request polling; this notification milestone does not broadcast new requests to every nearby helper.

## Operational notes

Apply the migration with `alembic upgrade head`. Notification retention, cleanup policy, delivery preferences, external providers, rate limits and WebSocket infrastructure remain future work.
