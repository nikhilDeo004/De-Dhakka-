# Member profiles and role onboarding

This milestone adds the first authenticated profile APIs for riders, helpers and garage applicants.

## Member profile
- `GET /api/v1/members/me` returns the signed-in member's helper settings and garage application status.
- `PUT /api/v1/members/helper-settings` saves helper availability, licence and vehicle details, travel radius (500–2,000 m), and push method.
- Enabling helper availability requires a licence number, vehicle type, vehicle number and UPI ID. Riders can still use the account without enabling helper mode.

## Garage onboarding
- `POST /api/v1/members/garage-registration` submits a garage application.
- `GET /api/v1/members/garage-registration` returns the applicant's own application.
- New applications always start as `pending`. A public request cannot assign the garage role or mark a garage verified.
- Admin-only review endpoints:
  - `GET /api/v1/members/admin/garages`
  - `PATCH /api/v1/members/admin/garages/{garage_id}` with `decision` = `verified`, `rejected` or `suspended`.
- Only a verified application promotes its owner to the `garage` role. Rejection or suspension removes that role and returns the owner to `rider`.

## Database
Migration `0003_member_profiles` adds helper settings to `users` and creates `garage_profiles`. Apply with:

```bash
cd services/api
alembic upgrade head
```

## Important boundaries / remaining work
- Garage verification is an admin decision; the admin account must be provisioned through a trusted operator process. There is no public admin-registration endpoint.
- Helper eligibility currently checks that licence/vehicle/UPI fields are present, not that a licence is legally valid. Verification workflow and evidence policy remain to be designed.
- Coordinates, service hours, travel coverage, shop photos, and garage availability are not yet collected.
- These endpoints do not yet implement the full multi-step sign-up experience, permissions, notifications, or dashboard navigation.
- Add request throttling, audit logs for admin decisions, automated API tests, and privacy/retention controls before a public pilot.
