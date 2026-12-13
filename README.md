# Dispatch API

Multi-tenant B2B operations and knowledge-copilot backend. This repository implements the Dispatch scope from the supplied blueprint through **Month 3, Week 9**: Python core utilities, FastAPI/PostgreSQL infrastructure, authentication/RBAC, workspace/ticket/document APIs, and structured LLM ticket triage.

> The blueprint's former product name, OpsFlow AI, is replaced by **Dispatch** throughout this implementation.

## Implemented scope

- Typed domain objects, custom exceptions, retry/timing decorators, safe CSV/JSON loading, async batch processing, HTTPX webhook client.
- Versioned FastAPI API (`/api/v1`), Pydantic validation, async SQLAlchemy 2.x models and Alembic migrations.
- Organizations, users, workspaces, documents, tickets, audit logs, refresh-token records.
- Password hashing, JWT access tokens, rotating refresh tokens, Admin/Manager/Agent role checks.
- Organization/workspace-scoped data access, cursor pagination, request-ID middleware and structured logging.
- Groq-backed structured ticket triage: intent, urgency, sentiment and entities.

## Architecture

```text
app/
  api/v1/          HTTP routers and dependencies
  core/            settings, database, security, middleware, logging
  domain/          typed domain models, exceptions, decorators
  models/          SQLAlchemy persistence models
  schemas/         API request/response schemas
  services/        LLM triage and application services
  utils/           document parsing, batch processing, webhook client
alembic/            database migrations
tests/              unit and API tests
```

## Quick start

Requires Python 3.12+ and PostgreSQL.

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`, PostgreSQL `DATABASE_URL`, and optional Groq credentials.
4. Create the database, then run migrations:

   ```bash
   alembic upgrade head
   ```

5. Start the API:

   ```bash
   uvicorn app.main:app --reload
   ```

6. Open `http://127.0.0.1:8000/docs`.

## Configuration

All settings are environment-driven. Never commit `.env` or real credentials. `GROQ_API_KEY` may be empty; the API still starts, but the triage endpoint returns `503` until configured.

For local tests, SQLite is supported by setting `DATABASE_URL=sqlite+aiosqlite:///./dispatch_test.db`.

## Main endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| POST | `/api/v1/auth/register` | Create organization and first admin |
| POST | `/api/v1/auth/login` | Obtain access/refresh tokens |
| POST | `/api/v1/auth/refresh` | Rotate refresh token |
| POST | `/api/v1/auth/logout` | Revoke refresh token |
| GET/POST | `/api/v1/workspaces` | List/create workspaces |
| GET/POST | `/api/v1/tickets` | List/create tickets |
| GET/PATCH | `/api/v1/tickets/{ticket_id}` | Read/update a ticket |
| POST | `/api/v1/tickets/{ticket_id}/triage` | Structured LLM triage |
| GET/POST | `/api/v1/documents` | List/upload CSV or JSON documents |

All protected endpoints require `Authorization: Bearer <access_token>`. Every workspace-owned query is scoped to the authenticated user's organization and membership.

## Tests

```bash
pytest
```

Tests cover domain utilities, safe document parsing, and core API behavior. For integration tests, use a dedicated test database; never point tests at production data.

## Important production hardening

This is a development foundation, not a production security certification. Before real customer data: configure HTTPS and secret management, add email verification/password reset, enforce upload size and malware scanning at the edge, add per-user/workspace membership management and audit retention policies, run migrations in deployment, configure backups, and perform security/load testing.
