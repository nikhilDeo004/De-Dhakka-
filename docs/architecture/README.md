# Architecture notes

## Phase 1 foundation

The initial deployment is a modular monolith:

- React SPA/PWA shell in `apps/web`.
- FastAPI HTTP API in `services/api`.
- PostgreSQL/PostGIS for relational and geospatial data.
- Redis will be introduced for cache, WebSocket coordination and background work when those modules are implemented.

## Service boundaries planned

- Identity and members
- Location and availability
- Push Help requests and matching
- Jobs and lifecycle
- Notifications
- Payments and payment confirmations
- Ratings and trust/safety
- Garages, quotes and garage jobs
- Admin and audit

Keep these as Python modules in one FastAPI deployment initially. Do not split into microservices until scale or operational needs justify it.

## Deployment direction

- Frontend: static React build behind a CDN.
- API: containerised FastAPI service.
- Database: managed PostgreSQL with PostGIS.
- Redis: managed instance when asynchronous/realtime workflows arrive.
- Secrets: hosting provider secret manager/environment, never committed.
- Environments: local, staging and production.
