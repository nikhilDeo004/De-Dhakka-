# Push Help request and matching API

This milestone introduces the first backend lifecycle for community push assistance.

## Rider endpoints

- `POST /api/v1/push-help/requests` creates a request with issue description, coordinates, a human-readable location label, optional destination, and offered fare.
- Fare is expressed in whole INR and currently has a minimum of ₹50.
- A request starts as `open`, uses a 1 km initial matching radius, and expires after 15 minutes.
- `GET /api/v1/push-help/requests/{request_id}` reads the request for its rider or assigned helper.
- `POST /api/v1/push-help/requests/{request_id}/cancel` lets the rider cancel before help starts.

A rider cannot have another unexpired open or active request at the same time.

## Helper endpoints

- `PUT /api/v1/push-help/location` updates the signed-in helper's current coordinates.
- `GET /api/v1/push-help/nearby` lists open requests within both the helper's configured radius and the request's matching radius.
- `POST /api/v1/push-help/requests/{request_id}/accept` claims a request. Acceptance is a conditional database update, so only one helper can win a request even if several accept concurrently.
- `PATCH /api/v1/push-help/requests/{request_id}/status` advances the assigned job through `arrived`, `in_progress`, and `completed`.

Helpers must have helper mode enabled and a location updated within the last 15 minutes. Nearby listings omit exact coordinates; the exact pickup coordinates are returned only to the rider and assigned helper after acceptance.

## Lifecycle

```text
open -> accepted -> arrived -> in_progress -> completed
  |         |          |
  +---------+----------+ -> cancelled (rider only, before work starts)
```

Expired requests are not shown to helpers and cannot be accepted. The matching radius expands automatically while a request remains open: 1 km for the first 3 minutes, 3 km from 3–6 minutes, and 5 km from 6 minutes until expiry. Expansion is calculated at read/match time; no background worker is required. A helper\u0027s configured service radius remains a hard cap.

## Database

Migration `0004_push_help` adds helper location fields and the `push_help_requests` table.

```bash
cd services/api
alembic upgrade head
```

## Current limitations / next work

- Matching currently uses a Haversine distance calculation over up to 100 recent open requests. It does not yet use a PostGIS spatial index or push notifications.
- Helper location freshness is checked at 15 minutes; a background location update strategy and explicit helper privacy controls still need product review.
- There is no realtime websocket, push/SMS alert, contact relay, payment collection/verification, rating, dispute or SOS workflow yet. Radius expansion is implemented as elapsed-time matching logic, not a background worker.
- The offered amount is only stored as a rider/helper agreement. It is not charged by De Dhakka! and payment is not verified by this API. The proposed 100% helper fare / direct UPI arrangement remains subject to product and legal review.
- Add automated integration tests, rate limits, audit events, and request expiry cleanup before a public pilot.
- In an emergency, users must call 112; this service does not guarantee emergency response or helper conduct.
