# De Dhakka! 🛵

**Gadi band padli? Arey, De Dhakka!**

A community-first roadside assistance platform, starting with two-wheelers in India. De Dhakka! connects riders with nearby community helpers for push assistance and, separately, with verified garages for professional roadside services.

## Product principles

- Community-first: helpers keep 100% of the agreed Push Help fare.
- Safety-first: the platform facilitates connections; it does not guarantee conduct or emergency response. In an emergency, call **112**.
- Mobile-first, responsive on desktop, and designed for slow networks.
- English and Roman Marathi mix (no Devanagari in the product UI).
- Push Help and Garage Help are distinct service modules.

## Technology

- Frontend: React, TypeScript, Vite
- Backend: FastAPI, Pydantic, SQLAlchemy, Alembic
- Data: PostgreSQL with PostGIS
- Cache and job infrastructure: Redis (introduced with asynchronous workflows)
- Local development: Docker Compose

## Repository layout

```text
.
├── apps/
│   └── web/              # React + TypeScript frontend
├── services/
│   └── api/              # FastAPI backend
├── docs/                 # Architecture, product and operations docs
├── infra/                # Local and deployment infrastructure
├── docker-compose.yml
└── .env.example
```

## Local development

Requirements: Docker Desktop (or Docker Engine + Compose), Git.

1. Copy `.env.example` to `.env`.
2. Start the services:

   ```bash
   docker compose up --build
   ```

3. Open:
   - Web: http://localhost:5173
   - API docs: http://localhost:8000/docs
   - API health: http://localhost:8000/health

## Status

The repository is being bootstrapped in incremental, deployable phases. The first milestone is the local/staging foundation and responsive brand shell. Authentication, location matching, Push Help, safety workflows and Garage Help will be implemented in later milestones.

## Safety

De Dhakka! is a community connection service, not an emergency service. Users should contact emergency services (112 in India) first when there is immediate danger or a medical emergency.
