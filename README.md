# Multi-Link Credential Manager

A React + FastAPI application that acts as an authentication gateway in front of external websites. Each link has a separate credential namespace: login checks both the requested link and the credential's `link_id`.

> Important: this gateway does **not** sign users into third-party websites. It only authorizes opening the configured destination. Do not collect external-site passwords. Use the external provider's authorized SSO/API if you need downstream sign-in.

## Stack
- Frontend: React, Vite, React Router, Axios, Tailwind CSS, Lucide
- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL, JWT, Argon2
- Deployment target: Render (frontend + backend) + Neon PostgreSQL

## 1. Run locally

### Backend (Python 3.12 recommended)
```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows CMD; use cp on macOS/Linux
```
Set `JWT_SECRET` to a long random value and optionally set `DATABASE_URL`.
For local SQLite, the example URL works. For Neon, use the Neon pooled or direct connection URL in SQLAlchemy-compatible form, e.g. `postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require`.

Create the first administrator (no public registration):
```bash
python -m app.cli --name "Admin" --email "admin@example.com" --password "ChangeThisToAStrongPassword123!"
```
Start API:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs: http://127.0.0.1:8000/docs

### Frontend
In another terminal:
```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open http://localhost:5173 and sign in with the admin created above.

## 2. Main routes
- Admin: `/login`, `/admin`, `/admin/links`, `/admin/credentials`, `/admin/logs`
- Per-link user gateway: `/access/{slug}` (example `/access/hospital-portal`)

## 3. Environment
Backend `.env`:
- `DATABASE_URL`: SQLAlchemy database URL
- `JWT_SECRET`: strong secret, never expose in frontend
- `FRONTEND_ORIGINS`: comma-separated allowed frontend origins
- `COOKIE_SECURE`: reserved for secure-cookie deployment configuration
- `ACCESS_TOKEN_MINUTES`, `ACCESS_SESSION_HOURS`

Frontend `.env`:
- `VITE_API_URL`: backend base URL

## 4. Deploy frontend + backend to Render

The repository includes a root-level `render.yaml` Blueprint for both services.

1. Push the complete repository to GitHub, keeping `render.yaml` at the repository root.
2. Create a PostgreSQL database with Neon (or another persistent PostgreSQL provider). Use a SQLAlchemy URL beginning with `postgresql+psycopg://`.
3. In Render, choose **New + → Blueprint** and connect this GitHub repository.
4. Enter the prompted backend values: `DATABASE_URL`, `BOOTSTRAP_ADMIN_NAME`, `BOOTSTRAP_ADMIN_EMAIL`, and `BOOTSTRAP_ADMIN_PASSWORD` (at least 12 characters). Render generates `JWT_SECRET`.
5. Apply the Blueprint. It creates the FastAPI backend and the Vite static frontend.
6. Open the backend `/health` URL and then open the frontend URL. Sign in with the bootstrap administrator credentials.

The Blueprint sets `VITE_API_URL` on the frontend and `FRONTEND_ORIGINS` on the backend using the service names in `render.yaml`. If Render assigns a different public hostname, update both variables to the actual public URLs and redeploy the affected service. `VITE_API_URL` is embedded at frontend build time, so changing it requires a frontend redeploy.

After the first successful administrator creation, remove `BOOTSTRAP_ADMIN_NAME`, `BOOTSTRAP_ADMIN_EMAIL`, and `BOOTSTRAP_ADMIN_PASSWORD` from the backend environment and redeploy. The administrator record remains in PostgreSQL. See `README-RENDER-FREE.md` for detailed setup and troubleshooting.

## 5. Security notes before production
- Passwords are Argon2-hashed; generated passwords are returned once on create/reset.
- Credential lookup is scoped by both `link_id` and normalized email.
- Sessions store a SHA-256 token fingerprint and are revocable on logout.
- URLs are restricted to HTTP/HTTPS and URLs containing embedded userinfo are rejected.
- Admin APIs require an admin JWT. User tokens are a separate token type.
- CORS origins must be explicitly configured.
- Rate limiting is configured globally; consider stricter per-login throttles, monitoring, and WAF controls before public launch.
- Add CSRF protection if switching to cookie-based authentication.
- Add pagination, retention policies, backups, MFA, and automated security tests before high-volume production use.
- The admin interface is a starter management UI; verify all business workflows and authorization cases in a staging environment before exposing it publicly.

## 6. Known scope
This package provides a functional starter implementation of link and credential management, per-link login, session verification/logout, activity logs, CSV exports, and admin audit records. The destination site remains independently responsible for its own authentication.
