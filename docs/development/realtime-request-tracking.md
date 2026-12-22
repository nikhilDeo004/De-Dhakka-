# Live request updates

## WebSocket endpoints

Both endpoints require an authenticated access token. The browser connects, then sends the token as its first WebSocket message:

```json
{"access_token":"<access-token>"}
```

- `/ws/push-help/requests/{request_id}`
- `/ws/garage-help/requests/{request_id}`

After authentication, the server sends a `request.updated` event containing the current request state when it changes. A heartbeat is sent every 20 seconds while idle.

## Authorization and lifecycle

- Push Help streams are available only to the rider and the currently assigned helper.
- Garage Help streams are available only to the requesting rider and the owner of the selected garage.
- Access tokens must be valid access tokens and are checked for expiry during the connection.
- Inactive accounts are disconnected.
- Browser origins are checked against configured `CORS_ORIGINS`.
- Connections close when a request is completed or cancelled, or when the participant is no longer authorized.

## Client behavior

The Push Help rider and assigned-helper panels and the Garage Help rider request panel use WebSockets for request status changes. They reconnect after temporary disconnections. Nearby helper discovery and incoming garage request lists continue to use their existing periodic HTTP refresh; those are not live broadcast streams.

## Current implementation and limits

The WebSocket connection currently checks the shared PostgreSQL request row every two seconds and sends only changed snapshots. This provides near-real-time delivery to connected participants, but it is not an event-driven pub/sub bus. Each active connection adds database reads. Before high traffic or multiple API replicas, replace the per-connection database polling with a shared Redis pub/sub or managed event bus, add connection quotas and load tests, and monitor socket/database capacity.

This feature does not add continuous/background GPS tracking, map navigation, helper-to-rider chat, voice/video calls, mobile push notifications, SMS, or guaranteed delivery. Coordinates are request pickup coordinates, not a continuously updated live location.
