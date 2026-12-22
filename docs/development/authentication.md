# Authentication & member management

## Included
- Phone OTP request and verification with a development-only console delivery adapter.
- Google Identity Services frontend button and server-side Google ID-token verification.
- Short-lived JWT access tokens and opaque, rotating, revocable refresh sessions.
- Member profile endpoints and a server-controlled default member role.
- User, OTP challenge and refresh-session persistence through Alembic.
- Role dependency helper for future garage/admin routes.
- Responsive React onboarding in the De Dhakka orange/cream/charcoal theme.

## API
- `POST /api/v1/auth/otp/request`
- `POST /api/v1/auth/otp/verify`
- `POST /api/v1/auth/google`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`
- `PATCH /api/v1/auth/me`

## Local setup
Set `VITE_API_BASE_URL` to the API v1 base URL. For Google sign-in, set `GOOGLE_CLIENT_ID` for the API and `VITE_GOOGLE_CLIENT_ID` for the web app to the same Google OAuth web client ID. Add local and production origins to the Google OAuth client configuration.

## Production blockers (must be completed before public launch)
1. Integrate an SMS gateway adapter and configure credentials, delivery callbacks and sender/template approvals. Development OTP is never returned in production; production requests intentionally return 503 until an SMS provider is configured.
2. Add rate limiting per phone, IP and device, plus abuse monitoring. Do not expose OTP endpoints publicly before this is enabled.
3. Set a unique high-entropy `SECRET_KEY` in a secret manager. Never use the example value.
4. Configure the exact Google OAuth web client ID and allowed origins.
5. Enforce HTTPS, secure frontend token storage, and refresh-session cleanup. Current frontend storage is sessionStorage for this development milestone.
6. Add consent capture, account deletion, audit logging and privacy retention rules.
7. Garage/admin roles must be assigned only by trusted admin workflows after verification; public registration cannot select privileged roles.
8. Add OTP resend cooldown, phone normalization and provider-level fraud controls.
