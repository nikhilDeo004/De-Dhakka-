# Safety, SOS and emergency contacts

## Scope

This milestone adds authenticated emergency-contact management, SOS incident recording, member safety reports, in-app notifications to active administrators, and a member-facing safety panel.

## API

All routes require a valid bearer access token unless noted otherwise.

- `GET /api/v1/safety/emergency-contacts` — list the current member's saved contacts.
- `POST /api/v1/safety/emergency-contacts` — save a contact. Maximum five per member; duplicate phone numbers are rejected.
- `DELETE /api/v1/safety/emergency-contacts/{contact_id}` — remove a contact owned by the current member.
- `POST /api/v1/safety/sos` — create an SOS incident with optional coordinates/location label and a snapshot of saved contacts.
- `POST /api/v1/safety/reports` — submit a safety report for admin review. A reported user ID is optional.
- `GET /api/v1/safety/incidents/mine` — list the current member's latest 50 incidents.
- `GET /api/v1/safety/admin/incidents` — admin-only review queue (latest 100).

SOS creation sends in-app notifications to active admins and to saved contacts whose phone number matches an active De Dhakka account. The incident stores a snapshot of contacts at the time of the SOS, so later contact edits do not rewrite the incident record.

## Important limitations and safety wording

- This feature does **not** call 112, dispatch emergency services, place phone calls, or send SMS. In-app alerts are not a substitute for emergency response.
- Members should call India's emergency number **112** immediately if anyone is in immediate danger.
- Saved contacts without a matching active De Dhakka account are stored with the incident snapshot but are not notified by this version.
- There is no background location tracking; the SOS UI requests one browser location reading at trigger time, and still submits if location permission is denied.
- Admin incident review currently lists records; status transitions, audit trail, escalation ownership, and admin resolution tools are future work.
- The platform does not guarantee member conduct or emergency response. Users should meet in public, verify identities, and avoid unsafe roadside activity.

## Migration

Apply `alembic upgrade head` to create `emergency_contacts` and `safety_incidents` via migration `0007_safety`.

## Before a public pilot

Add and test an SMS/voice provider with delivery receipts and consent, define an on-call admin escalation process, add rate limits and abuse controls, protect precise location data with a retention policy, and complete legal/privacy and emergency-response review.
