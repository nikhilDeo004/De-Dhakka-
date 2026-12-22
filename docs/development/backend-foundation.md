# Backend foundation

## Five foundation tasks

1. Modular FastAPI package layout: `core`, `api`, `modules`, and `models`.
2. SQLAlchemy 2 engine/session and a request-scoped `get_db` dependency.
3. Alembic migration environment wired to application settings and model metadata. The first migration enables PostGIS.
4. Pydantic Settings for environment-driven configuration; `.env` is local-only.
5. Consistent success envelope (`success`, `message`, `data`, `meta`) and error envelope (`success`, `message`, `error.code`, `error.details`).

## Run migrations locally

With Docker Compose running:

```bash
docker compose exec api alembic -c alembic.ini upgrade head
```

Create a migration after adding ORM models:

```bash
docker compose exec api alembic -c alembic.ini revision --autogenerate -m "describe change"
```

Review generated migrations before applying them. Autogeneration is not a substitute for review.
