# Implementation Notes — Notification API (Assessment BE-016)

## 1. Approach & Architecture
The goal of Assessment BE-016 is to deliver a focused, standalone backend prototype that **lists and marks notifications as read per user** in a simulated environment, with clear schemas, validation, persistence, consistent errors, automated tests, and zero hardcoded secrets.

The codebase follows a clean layered structure:
- **Configuration Layer (`app/config.py`)**: Uses `pydantic-settings` to load `APP_NAME`, `APP_ENV`, `DATABASE_URL`, and `API_KEY` from environment variables or a local `.env` file.
- **Persistence Layer (`app/database.py`, `app/models.py`, `app/seed.py`)**: Uses SQLAlchemy 2.0 ORM with SQLite by default (`notifications.db`) and a composite index `(user_id, is_read, created_at)` for fast per-user queries. Because SQLAlchemy is used with a `DATABASE_URL` setting, switching to PostgreSQL requires only changing `DATABASE_URL` in `.env`. On startup, `seed_notifications()` idempotently populates 6 simulated notifications across 3 users (`user_101`, `user_102`, `user_103`).
- **Validation & Schema Layer (`app/schemas.py`)**: Pydantic v2 models strictly define request parameters, response payloads (`NotificationListResponse`, `MarkReadResponse`, `MarkAllReadResponse`, `HealthResponse`), and the error envelope (`ErrorEnvelope`).
- **Security & Error Layer (`app/auth.py`, `app/errors.py`)**:
  - `require_api_key` validates the `X-API-Key` header using constant-time `hmac.compare_digest`.
  - Global exception handlers convert `AppError`, `RequestValidationError` (`422`), `StarletteHTTPException`, and unexpected `500` errors into a single uniform JSON structure.
- **API Route Layer (`app/routes.py`, `app/main.py`)**: Implements the REST endpoints and attaches OpenAPI metadata for automatic Swagger documentation at `/docs`.

---

## 2. Tools & Libraries Used
| Tool / Library | Purpose | Why Chosen |
|---|---|---|
| **Python 3 + FastAPI** | Web framework | High performance, automatic OpenAPI/Swagger UI, native Pydantic v2 validation |
| **SQLAlchemy 2.0** | ORM & DB abstraction | Clean typed models, SQLite out-of-the-box with zero-effort PostgreSQL portability |
| **SQLite** | Local persistence | File-based, zero external setup for reviewers cloning the repository |
| **Pydantic Settings** | Configuration | Type-safe `.env` loading and validation |
| **pytest + httpx** | Automated testing | Fast, isolated test runs using `TestClient` and temporary SQLite databases |
| **Postman / curl** | Manual verification | Interactive endpoint testing and demoing |
| **python-pptx** | Presentation | Programmatic generation of the `.pptx` submission deck |

---

## 3. Key Business Rules & Edge Cases Handled
1. **Per-User Ownership & Isolation**:
   - Every query filters by `Notification.user_id == user_id`.
   - When marking a notification as read, the query checks **both** `id == notification_id` and `user_id == user_id`. Cross-user attempts return `404 NOTIFICATION_NOT_FOUND`, preventing unauthorized modification and avoiding leaking whether a notification ID belongs to another user.
2. **Idempotent Mark-as-Read**:
   - Repeated `PATCH .../read` requests on an already-read notification return `200 OK` with `already_read: true` and preserve the original `read_at` timestamp rather than throwing an error or overwriting history.
3. **Pagination & Input Boundaries**:
   - `limit` is constrained to `1..100` and `offset` to `>= 0`.
   - `user_id` and `notification_id` path parameters are validated against `^[a-zA-Z0-9_-]+$` (max length 64).
   - Unknown users return `200 OK` with an empty `items` list (`total: 0`, `unread_count: 0`).
4. **Secrets Hygiene**:
   - `.env`, `*.db`, and `MyEnvironment/` are excluded in `.gitignore`.
   - `.env.example` contains only placeholder values.

---

## 4. Verification Summary
- **Automated Tests (`pytest -v`)**: 10/10 tests passing, covering:
  - Health check (`GET /health`)
  - Missing and invalid `X-API-Key` (`401 UNAUTHORIZED`)
  - Per-user listing, `is_read` and `type` filters, and unknown user empty state
  - Pagination boundaries (`limit=0`, `limit=101`) and invalid `user_id` (`422 VALIDATION_ERROR`)
  - Mark-as-read state transition and repeated-request idempotency
  - Cross-user isolation (`404 NOTIFICATION_NOT_FOUND`)
  - Non-existent notification ID (`404 NOTIFICATION_NOT_FOUND`)
  - Bulk `read-all` and repeated `read-all` idempotency

