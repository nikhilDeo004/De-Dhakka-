# Authentication & member management

## Included in this milestone
- Phone OTP request and verification endpoints.
- Google ID-token verification on the API.
- Short-lived JWT access tokens and rotating, revocable refresh sessions.
- Member profile endpoints and server-controlled default member role.
- User, OTP challenge and refresh-session persistence.
- Basic role dependency for future garage/admin routes.
- React sign-in and registration experience with the De Dhakka orange/cream/charcoal theme.

## API
- `POST /api/v1/auth/otp/request`
- `POST /api/v1/auth/otp/verify`
- `POST /api/v1/auth/google`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`
- `PATCH /api/v1/auth/me`

## Before production
1. Implement an SMS gateway adapter and configure credentials, delivery callbacks and sender/template approvals. Development OTP is never returned in production.
2. Add rate limiting per phone, IP and device, plus abuse monitoring. Do not expose this API publicly before that is enabled.
3. Set a unique high-entropy SECRET_KEY in a secret manager. Never use the example value.
4. Configure the exact Google OAuth web client ID and allowed origins.
5. Enforce HTTPS, secure frontend token storage, CSRF protections if cookies are adopted, and refresh-session cleanup.
6. Add consent capture, account deletion, audit logging and privacy retention rules.
7. Garage/admin roles must be assigned only by trusted admin workflows after verification; public registration cannot select a privileged role.

OTP request currently uses a development-only console adapter. Production intentionally returns 503 until an SMS provider is integrated.
