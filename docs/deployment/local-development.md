# Local development

## Prerequisites

- Docker Desktop or Docker Engine with Docker Compose v2
- Git

## Start

```bash
cp .env.example .env
docker compose up --build
```

Services:

- React/Vite: http://localhost:5173
- FastAPI docs: http://localhost:8000/docs
- FastAPI health: http://localhost:8000/health
- PostgreSQL/PostGIS: localhost:5432

Stop services:

```bash
docker compose down
```

Stop and remove local database data (destructive):

```bash
docker compose down -v
```

## Environment safety

The values in `.env.example` are local-development placeholders only. Use unique credentials and a managed secret store for staging and production. Never commit `.env` or production credentials.

## First deployment shape

- Build the frontend with `npm run build` and publish `apps/web/dist` to a static hosting/CDN provider.
- Build the API image from `services/api/Dockerfile` and run it as a container service.
- Provision managed PostgreSQL with PostGIS.
- Add managed Redis when background jobs and distributed realtime coordination are implemented.
- Configure HTTPS, CORS origins, health checks, logs, backups and alerts before pilot traffic.
