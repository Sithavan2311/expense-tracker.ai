# Expense Tracker — Full-Stack Personal Finance App

A production-ready personal finance web application built with **React**, **FastAPI**, **PostgreSQL**, **SQLAlchemy**, **Alembic**, **Docker**, and **GitHub Actions CI/CD**.

---

## Architecture Overview

```text
React + Vite + Tailwind (Port 5173 / 3000)
        │  REST/JSON + JWT Bearer Token
        ▼
FastAPI + Pydantic v2 + SQLAlchemy 2.0 (Port 8000)
        │  Parameterized ORM + Alembic Migrations
        ├──────────────────────────┐
        ▼                          ▼
PostgreSQL 16 (Port 5432)     AI Insights Service (Read-Only, Anonymized)
```

### Tech Stack
- **Frontend:** React 18, Vite, Tailwind CSS, shadcn/ui-pattern multi-color components, Recharts, Lucide Icons, Vitest + React Testing Library.
- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, `psycopg[binary]`, `PyJWT`, `bcrypt`, `httpx`, `pytest`.
- **Database:** PostgreSQL (managed via **pgAdmin** or Docker).
- **DevOps:** Docker, Docker Compose, Nginx, GitHub Actions CI/CD.

---

## Features & Pages
- **Public:** Landing Page, Register (strong password policy), Login (JWT).
- **Protected Workspace:** Dashboard (KPIs, Monthly Income vs Expenses BarChart, Category PieChart, AI Financial Insights + Ask AI), Income Ledger, Expense Ledger, Categories, Monthly Budgets (progress bars + automated alerts), Reports (date/category filters + CSV export), Profile, and Settings (currency + alert threshold + notifications).

---

## Local Development Setup (Windows + pgAdmin)

### 1. Database Setup (pgAdmin / PostgreSQL)
1. Open **pgAdmin** and create a database named `expense_tracker`.
2. Copy `.env.example` to `.env` at the project root (`D:\Sithavan Project\expense-tracker\.env`) — one single `.env` file configures Backend, Frontend (`VITE_*`), and Docker PostgreSQL:
   ```env
   APP_ENV=development
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
   POSTGRES_DB=expense_tracker
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=YOUR_PG_PASSWORD
   DATABASE_URL=postgresql+psycopg://postgres:YOUR_PG_PASSWORD@localhost:5432/expense_tracker
   JWT_SECRET_KEY=replace-with-a-strong-32-plus-character-random-secret
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   REDIS_URL=
   AI_API_KEY=
   ```
3. Run Alembic migrations to create all 6 tables (`users`, `categories`, `expenses`, `income`, `budgets`, `notifications`):
   ```powershell
   cd "D:\Sithavan Project\expense-tracker\backend"
   .\.venv\Scripts\alembic.exe upgrade head
   ```

### 2. One-Command Startup (Backend + Migrations + Frontend)
From either the project root (`D:\Sithavan Project\expense-tracker`) or `frontend\`:
```powershell
npm run dev
```
This automatically checks Alembic migrations (when root `.env` exists), starts **FastAPI** on `http://localhost:8000`, and starts **React Vite** on `http://localhost:5173`.
- Swagger API Docs: `http://localhost:8000/docs`
- Detailed Endpoint Reference: [backend/API_DOCS.md](backend/API_DOCS.md)

*(To start them separately instead: run `.\.venv\Scripts\python.exe run.py --reload --port 8000` in `backend\` and `npm run dev:ui` in `frontend\`.)*

---

## Running with Docker Compose
```bash
docker compose up --build
```
- **Frontend (Nginx):** `http://localhost:3000`
- **Backend (FastAPI):** `http://localhost:8000/docs`
- **PostgreSQL:** `localhost:5432`

---

## Running Tests
- **Backend (`52` tests):**
  ```powershell
  cd "D:\Sithavan Project\expense-tracker\backend"
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend (`11` tests + production build):**
  ```powershell
  cd "D:\Sithavan Project\expense-tracker\frontend"
  npm test
  npm run build
  ```
See [TEST_PLAN.md](TEST_PLAN.md) for the complete QA matrix and [CODE_REVIEW.md](CODE_REVIEW.md) for engineering review notes.

---

## Deploying on Railway (Recommended All-in-One)
1. **Create a Railway Project** and add **PostgreSQL** + **Redis** databases.
2. **Backend Service** (`Root Directory: backend`, auto-uses `backend/railway.toml` + `backend/Dockerfile` + runs `alembic upgrade head`):
   - `APP_ENV=production`
   - `DATABASE_URL=${{Postgres.DATABASE_URL}}` *(auto-converted to `postgresql+psycopg://`)*
   - `REDIS_URL=${{Redis.REDIS_URL}}`
   - `JWT_SECRET_KEY=<strong-32+-char-random-secret>`
   - `CORS_ORIGINS=https://<your-frontend>.up.railway.app`
   - `FRONTEND_URL=https://<your-frontend>.up.railway.app`
   - Optional: `AI_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`
3. **Frontend Service** (`Root Directory: frontend`, auto-uses `frontend/railway.toml` + `frontend/Dockerfile`):
   - `BACKEND_URL=http://${{Backend.RAILWAY_PRIVATE_DOMAIN}}:${{Backend.PORT}}` *(keeps `/api/` same-origin so `HttpOnly` refresh cookies work without cross-site issues; or use `https://<your-backend>.up.railway.app`)*
   - Generate a public domain on Frontend (`https://<your-frontend>.up.railway.app`) and set `CORS_ORIGINS` + `FRONTEND_URL` on Backend to match it.
4. **CI/CD:** Push to GitHub (`main` branch) to trigger `.github/workflows/ci.yml`; connect Railway auto-deploy to `main` so passing builds deploy automatically.

## Live App

**Expense Tracker (free income & expense tracker app):** https://expense-tracker-ai.up.railway.app/

Track income & expenses, budgets, EMI/bill categories and split expenses with friends — 34 currencies incl. INR (₹), works in India and worldwide for students, freelancers and businesses.

## Production Operations

- **REDIS_URL is required in production** (app fails fast without it): token revocation and rate limiting are shared across gunicorn workers via Redis. Reference the Redis service variable.
- **SMTP is required for password-reset email delivery** (`SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`). Check `GET /health` → `password_reset_email` field.
- **Backups:** enable Railway Postgres point-in-time restore / snapshots for the database service; test restore before relying on it.
- **Error tracking:** no Sentry wired by default — enable Railway log retention/alerts, or add Sentry DSN handling when scaling.
