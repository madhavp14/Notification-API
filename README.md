# Notification API (Assessment BE-016)

A standalone REST API prototype built with **FastAPI**, **SQLAlchemy**, and **SQLite** to **list and mark notifications as read per user** in a simulated environment.

---

## Key Features
- **Per-User Notification Listing** (`GET /api/v1/users/{user_id}/notifications`):
  - Filter by `is_read` (`true` / `false`) and `type` (`info`, `alert`, `system`, `reminder`).
  - Offset/limit pagination (`limit` 1–100, `offset` >= 0) with `total` and `unread_count` metadata.
- **Mark Single Notification as Read** (`PATCH /api/v1/users/{user_id}/notifications/{notification_id}/read`):
  - Enforces strict **per-user ownership** (returns `404` if the notification belongs to another user or does not exist).
  - **Idempotent** on repeated requests: returns `200 OK` with `already_read: true` and preserves the original `read_at` timestamp.
- **Mark All Notifications as Read** (`PATCH /api/v1/users/{user_id}/notifications/read-all`):
  - Marks all unread notifications for the user as read and returns `updated_count`.
- **Consistent Error Envelope**:
  - All `4xx`/`5xx` errors return `{"error": {"code": "...", "message": "...", "details": [...]}}`.
- **Environment-Based Secrets**:
  - `API_KEY` and `DATABASE_URL` are loaded from `.env` (never committed to Git).

---

## Project Structure
```text
Notification API/
├── Backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── auth.py          # X-API-Key authentication dependency
│   │   ├── config.py        # Pydantic Settings (.env loader)
│   │   ├── database.py      # SQLAlchemy engine & session management
│   │   ├── errors.py        # Uniform ErrorEnvelope & exception handlers
│   │   ├── main.py          # FastAPI app, lifespan seeding, /health
│   │   ├── models.py        # Notification ORM model
│   │   ├── routes.py        # Notification API endpoints
│   │   ├── schemas.py       # Pydantic v2 request/response/error schemas
│   │   └── seed.py          # Simulated dataset seeder
│   ├── tests/
│   │   ├── conftest.py      # Isolated temporary SQLite fixture
│   │   └── test_notifications.py
│   ├── .env.example
│   ├── Procfile
│   ├── pyproject.toml
│   ├── railway.json
│   └── requirements.txt
├── postman/
│   └── Notification_API.postman_collection.json
├── .gitignore
├── IMPLEMENTATION_NOTES.md
├── README.md
└── render.yaml
```

---

## Setup & Running Locally

### 1. Create and activate a virtual environment
```powershell
python -m venv MyEnvironment
.\MyEnvironment\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
cd Backend
pip install -r requirements.txt
```

### 3. Configure environment variables
```powershell
Copy-Item .env.example .env
```
Edit `Backend/.env` and set your local `API_KEY` (e.g., `API_KEY=my-local-dev-key`).

### 4. Start the API server (from inside `Backend/`)
```powershell
uvicorn app.main:app --reload
```
- Interactive Swagger UI: **http://127.0.0.1:8000/docs**
- Health check: **http://127.0.0.1:8000/health**

---

## Running Automated Tests (from inside `Backend/`)
```powershell
pytest -v
```
Tests run against an isolated temporary SQLite database (`tmp_path`), leaving your local `notifications.db` untouched.

---

## Live Deployment & Reviewer Guide (Render)

### Live URL
- **Base URL**: https://notification-api-50ke.onrender.com
- **Swagger UI (Interactive Docs)**: https://notification-api-50ke.onrender.com/docs
- **Health Check**: https://notification-api-50ke.onrender.com/health

### Quick Verification for Reviewers
1. Open https://notification-api-50ke.onrender.com/docs in any browser (no login required).
2. Click **Authorize** (top right) and enter the demo `X-API-Key` configured in the Render environment (shared in the submission notes).
3. Test with the pre-seeded simulated users:
   - `user_101` — 3 notifications (`11111111-1111-4111-8111-111111111101` read, `...102` & `...103` unread)
   - `user_102` — 2 notifications (`22222222-2222-4222-8222-222222222201` unread, `...202` read)
   - `user_103` — 1 unread notification (`33333333-3333-4333-8333-333333333301`)

### Deploying on Render (Free Tier)
1. Push this repository to GitHub.
2. In **Render Dashboard** → **New +** → **Web Service** (or **Blueprint** using `render.yaml`).
3. If creating a Web Service manually:
   - **Root Directory**: `Backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type**: `Free`
4. Under **Environment Variables**, set:
   - `APP_ENV=production`
   - `DATABASE_URL=sqlite:///./notifications.db`
   - `API_KEY=<your-generated-api-key>`
5. Deploy and copy your live `.onrender.com` URL above.

---

## API Examples (`curl`)
> Replace `replace-with-local-dev-api-key` with the `API_KEY` value in your `.env`.

### 1. Health Check (Success)
```bash
curl -s http://127.0.0.1:8000/health
```

### 2. List Notifications for `user_101` (Success)
```bash
curl -s -H "X-API-Key: replace-with-local-dev-api-key" \
  "http://127.0.0.1:8000/api/v1/users/user_101/notifications?is_read=false&limit=10&offset=0"
```

### 3. Mark a Notification as Read (Success & Repeated Idempotency)
```bash
curl -s -X PATCH -H "X-API-Key: replace-with-local-dev-api-key" \
  "http://127.0.0.1:8000/api/v1/users/user_101/notifications/11111111-1111-4111-8111-111111111102/read"
```
Running the exact same command a second time returns `200 OK` with `"already_read": true` and the same `read_at` timestamp.

### 4. Cross-User Access Attempt (Controlled `404` Error)
```bash
curl -s -X PATCH -H "X-API-Key: replace-with-local-dev-api-key" \
  "http://127.0.0.1:8000/api/v1/users/user_102/notifications/11111111-1111-4111-8111-111111111102/read"
```

### 5. Invalid Pagination Boundary (Controlled `422` Error)
```bash
curl -s -H "X-API-Key: replace-with-local-dev-api-key" \
  "http://127.0.0.1:8000/api/v1/users/user_101/notifications?limit=500"
```

### 6. Missing API Key (Controlled `401` Error)
```bash
curl -s "http://127.0.0.1:8000/api/v1/users/user_101/notifications"
```

