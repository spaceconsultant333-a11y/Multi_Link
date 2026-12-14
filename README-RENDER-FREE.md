# Deploy the full app to Render (frontend + backend)

This repository contains a Render Blueprint that deploys both services:

- **Backend:** FastAPI web service, `multi-link-credential-manager-api`
- **Frontend:** React + Vite static site, `multi-link-credential-manager-frontend`

## 1. Before deploying

1. Push the entire repository to GitHub. Keep `render.yaml` at the repository root.
2. Create a PostgreSQL database with a provider such as Neon. The app needs a persistent PostgreSQL database; do not use SQLite for production.
3. Copy the database connection string. Use the SQLAlchemy psycopg 3 form:

   `postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require`

   If the provider gives you `postgresql://...`, change the prefix to `postgresql+psycopg://...`. Keep special characters in the password URL-encoded.

## 2. Deploy both services together

1. In Render, choose **New + → Blueprint**.
2. Connect the GitHub repository containing this `render.yaml`.
3. Render reads the Blueprint and creates both the backend and frontend services.
4. When prompted for backend values, provide:
   - `DATABASE_URL`: your PostgreSQL connection string from step 1.
   - `BOOTSTRAP_ADMIN_NAME`: the first administrator's display name.
   - `BOOTSTRAP_ADMIN_EMAIL`: the first administrator's login email.
   - `BOOTSTRAP_ADMIN_PASSWORD`: a strong password of at least 12 characters.
5. Apply the Blueprint and wait for both services to finish deploying.

The Blueprint wires the frontend API URL and backend CORS origin using the service names in `render.yaml`. If Render assigns different public URLs, update these two values in the Render dashboard:

- Frontend service → Environment → `VITE_API_URL` = `https://YOUR-BACKEND.onrender.com` (then trigger a frontend redeploy; Vite embeds this value at build time).
- Backend service → Environment → `FRONTEND_ORIGINS` = `https://YOUR-FRONTEND.onrender.com` (then redeploy the backend).

## 3. Verify

- Backend health: `https://multi-link-credential-manager-api.onrender.com/health` should return `{"status":"ok"}`.
- Open the frontend: `https://multi-link-credential-manager-frontend.onrender.com`.
- Sign in using the bootstrap administrator email and password.

After confirming the first administrator was created successfully, remove `BOOTSTRAP_ADMIN_NAME`, `BOOTSTRAP_ADMIN_EMAIL`, and `BOOTSTRAP_ADMIN_PASSWORD` from the backend environment and redeploy. The admin account remains in PostgreSQL.

## 4. Render Free notes

- Free web services can spin down after inactivity; the first request after idle may take time to start.
- Static sites are served from Render's CDN.
- The backend filesystem is ephemeral. PostgreSQL must hold persistent application data.
- Never commit `.env` files, database credentials, admin passwords, or JWT secrets.

## Troubleshooting

- **Backend migration fails:** confirm `DATABASE_URL` uses `postgresql+psycopg://` and that the database is reachable.
- **Frontend shows a network/CORS error:** confirm `VITE_API_URL` points to the backend's public HTTPS URL and `FRONTEND_ORIGINS` exactly matches the frontend's public origin (no trailing slash). Redeploy both after changing them.
- **Frontend route returns 404 on refresh:** keep the SPA rewrite route in `render.yaml`.
- **Admin login fails:** confirm the bootstrap variables were set during the first successful backend startup. Bootstrap only creates an admin when no admin exists.
