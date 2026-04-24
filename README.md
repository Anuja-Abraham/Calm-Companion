# HealMe backend

FastAPI service for mental-health workflows: authentication (JWT), chat (Gemini), rule-based sentiment, background-only crisis keyword screening (logged, not exposed in API), journals with analytics, worksheets (templates + submissions), music suggestions, and optional multi-faith spiritual chat.

## Requirements

- Python 3.11+
- `GEMINI_API_KEY` for chat and spiritual explanation endpoints
- MySQL (optional) or SQLite (default)

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`: set `GEMINI_API_KEY`, a strong `JWT_SECRET`, and `DATABASE_URL` (MySQL URL or keep SQLite).

## Run

```bash
uvicorn app.main:app --reload
```

- API docs: http://127.0.0.1:8000/docs  
- Health: http://127.0.0.1:8000/health  
- Web UI: http://127.0.0.1:8000/app  
- Music player: http://127.0.0.1:8000/music/player  

## Database migrations (Alembic)

Schema changes are tracked under `alembic/`. By default the app still runs `create_all` on startup for frictionless local use.

- **Apply migrations manually:** from the project root, with the same `DATABASE_URL` as the app:

  ```bash
  alembic upgrade head
  ```

- **Also run migrations on each startup (optional):** set `RUN_MIGRATIONS_ON_STARTUP=true` in `.env`. The first migration adds a composite index on `journal_entries (user_id, created_at)` if it is missing.

## Tests

```bash
pytest
```

Tests use a separate SQLite file under `tests/`, disable in-process rate limiting, and stub Gemini so no API key is required.

## CORS and rate limiting

- **`ALLOW_ORIGINS`:** comma-separated list (e.g. `http://127.0.0.1:5500,http://localhost:3000`). Default in code is `*` if unset (dev only). Tighten for production.
- **`RATE_LIMIT_ENABLED`:** default `true`. Per-IP limits apply to auth, sentiment, spiritual chat, music recommend, journal create, chat, and worksheet AI. Set to `false` to disable (e.g. local load testing).

## First-time worksheet templates

After registering a user, call `POST /worksheets/seed` with a `Authorization: Bearer <token>` header to insert default CBT / gratitude / breathing templates (or create your own via `POST /worksheets/templates`).

## Auth usage

1. `POST /auth/register` or `POST /auth/login` → `access_token`  
2. Send `Authorization: Bearer <access_token>` on protected routes: `POST /chat`, journal, worksheet mutations, `POST /worksheets/seed`.  

`POST /sentiment` and `GET /worksheets/templates` are public unless you change the code.

## Stack

FastAPI, SQLAlchemy, PyJWT, passlib (pbkdf2_sha256), Google Generative AI (Gemini).
