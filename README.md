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
- **Backend (`49` tests):**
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

## Cloud Deployment Guide
1. **Database:** Provision PostgreSQL (Render, Railway, Supabase, or Neon) and copy its `DATABASE_URL`.
2. **Backend (Render / Railway / Fly.io):**
   - Root directory: `backend/` (uses `backend/Dockerfile`).
   - Set `APP_ENV=production`, a strong 32+ char `JWT_SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS=https://your-frontend-domain.vercel.app`, and optional `AI_API_KEY`.
3. **Frontend (Vercel / Netlify):**
   - Root directory: `frontend/`
   - Build command: `npm run build`, Output directory: `dist`
   - Set `VITE_API_BASE_URL=https://your-backend-domain/api/v1`.
4. **CI/CD:** Push to GitHub (`main` branch) to trigger `.github/workflows/ci.yml`, which automatically runs all backend & frontend tests and validates `docker-compose.yml`.
