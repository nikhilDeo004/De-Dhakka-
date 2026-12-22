# Admin operations and moderation

## Scope

The admin control room is available only to authenticated users whose server-side role is `admin`. API authorization is enforced by the existing `require_roles("admin")` dependency; hiding the dashboard in React is only a presentation choice, not the security boundary.

## Admin APIs

- `GET /api/v1/admin/overview` — member, garage and safety-incident counts.
- `GET /api/v1/admin/members` — latest 200 members.
- `PATCH /api/v1/admin/members/{member_id}/status` — suspend or reactivate a non-admin member with a required reason.
- `GET /api/v1/admin/actions` — latest 100 admin audit events.
- `PATCH /api/v1/admin/incidents/{incident_id}` — update incident status to `open`, `in_review`, `resolved`, or `dismissed`, with an optional review note.

Existing garage review endpoints are also included in the dashboard:

- `GET /api/v1/members/admin/garages`
- `PATCH /api/v1/members/admin/garages/{garage_id}` with `verified`, `rejected`, or `suspended`.

## Audit trail

Migration `0008_admin_operations` adds review metadata to safety incidents and an `admin_actions` table. Member status changes, garage application decisions and incident reviews record the acting admin, action, target, reason, structured details and timestamp.

## Guardrails

- Admin accounts cannot be suspended through member moderation.
- Admins cannot suspend their own account.
- Suspended accounts are blocked by the existing authenticated-user dependency.
- Member suspension does not delete user data.
- This is an operational starter dashboard, not a full case-management system. It does not provide evidence uploads, appeals, multi-admin approvals, immutable external audit export, or automated legal/compliance workflows.
- Garage verification in this workflow is an admin decision based on information supplied by the applicant; it does not independently validate licences, premises or identity.

## Migration

Run `alembic upgrade head` to add safety review metadata and the admin action audit table.
