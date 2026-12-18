# Code Review Log

## Module 1 — Frontend UI Shell, Validation & All 11 Pages

### Review Scope
- `frontend/src/components/ui/*`
- `frontend/src/components/layout/*`
- `frontend/src/components/TransactionManager.jsx`
- `frontend/src/services/*` (`api.js`, `financeService.js`, `localStore.js`)
- `frontend/src/utils/validators.js` & `formatters.js`
- `frontend/src/pages/*` (all 11 pages)
- `frontend/src/tests/*`

### Findings & Fixes

1. **Duplicate CRUD Logic Risk (Resolved cleanly by design)**
   - **Finding:** `IncomePage` and `ExpensesPage` share identical table, search, category filter, pagination, modal form, and delete confirmation flows.
   - **Fix:** Extracted a single parameterized `TransactionManager.jsx` component reused by both `IncomePage.jsx` (`emerald` theme, `source` field) and `ExpensesPage.jsx` (`rose` theme).

2. **Budget Modal Month Sync Bug in `BudgetPage.jsx` (Fixed)**
   - **Finding:** The "Set Budget" button inside the `EmptyState` opened the dialog without resetting `form.month` to the currently selected month filter, unlike the header button.
   - **Fix:** Extracted `openBudgetModal()` helper and wired both buttons to it so the selected month and cleared errors always stay in sync.

3. **Duplicate Budget Notifications & Missing Update Trigger in `localStore.js` (Fixed)**
   - **Finding:** `evaluateBudgetAlerts()` only ran on `createExpense` (not `updateExpense`), and repeated triggers could insert duplicate unread notifications with the same title and message.
   - **Fix:** Added `addNotificationIfUnique()` deduplication and invoked `evaluateBudgetAlerts()` inside `updateExpense()` as well.

4. **Node 26 `localStorage` & `ResizeObserver` Test Compatibility (Fixed)**
   - **Finding:** Under Node `v26.13.1`, Vitest failed with `TypeError: Cannot read properties of undefined (reading 'clear')` because Node's experimental `localStorage` global overrode `jsdom`'s storage.
   - **Fix:** Added a standard `Storage` implementation and `ResizeObserver` mock in `frontend/src/tests/setup.js`.

5. **Security & Validation Notes**
   - Client-side validation covers email format, password complexity, positive amount (`> 0` and `<= 999,999,999.99`, max 2 decimals), valid calendar dates (`>= 2000`, non-future), and description length (`<= 255`).
   - **Important Backend Reminder (Module 2/3):** `localStore.js` is strictly a local browser preview fallback (`btoa` placeholder). Real `bcrypt` password hashing, JWT signing, and PostgreSQL row-level user isolation will be enforced server-side in Module 2.

### Verification Status
- `vitest run`: **2 test files passed, 10/10 tests passed**.
- `vite build`: **Succeeded cleanly (`dist/` generated)**.

---

## Module 2 — Backend Core, PostgreSQL Schema, Alembic & Auth API

### Review Scope
- `backend/app/core/*` (`config.py`, `logging.py`, `security.py`)
- `backend/app/db/*` (`base.py`, `session.py`)
- `backend/app/models/*` (all 6 ORM models)
- `backend/alembic/*` (`alembic.ini`, `env.py`, `0001_initial_schema.py`)
- `backend/app/schemas/user.py`, `backend/app/repositories/user_repository.py`, `backend/app/services/auth_service.py`
- `backend/app/api/deps.py`, `backend/app/api/v1/auth.py`, `backend/app/api/v1/users.py`, `backend/app/main.py`
- `backend/tests/conftest.py`, `backend/tests/test_auth_and_users.py`

### Findings & Fixes

1. **Test Fixture Package-Name Shadowing in `backend/tests/conftest.py` (Fixed)**
   - **Finding:** Importing `import app.models` after `from app.main import app` rebound the local symbol `app` to the `app` package instead of the `FastAPI` instance (`AttributeError: module 'app' has no attribute 'dependency_overrides'`).
   - **Fix:** Ordered `import app.models` before `from app.main import app as fastapi_app`.

2. **Alembic Logging Config & Programmatic URL Override (Fixed)**
   - **Finding:** `alembic.ini` omitted `qualname` under `[logger_sqlalchemy]` and `[logger_alembic]`, causing `KeyError: 'qualname'` in `fileConfig()`, and `env.py` unconditionally overwrote `sqlalchemy.url`.
   - **Fix:** Added explicit `qualname` entries in `alembic.ini` and updated `alembic/env.py` to fall back to `settings.DATABASE_URL` only when `sqlalchemy.url` is unset.

3. **Production Default JWT Secret Guard in `backend/app/core/config.py` (Fixed)**
   - **Finding:** Starting the app with `APP_ENV=production` without overriding the dev-only default `JWT_SECRET_KEY` would allow weak token signing.
   - **Fix:** Added a Pydantic `@model_validator` in `Settings` that rejects `dev-only` or `< 32`-character secrets when `APP_ENV=production` (verified by `TC-BE-14`).

4. **Security & Data Integrity Checks**
   - Passwords hashed with `bcrypt` (`rounds=12`) and verified with `bcrypt.checkpw()`.
   - `UserResponse` never exposes `password_hash`.
   - Global exception handler logs full stack traces server-side while returning a generic `500` JSON body to clients.
   - User registration and starter category seeding execute atomically in a single transaction (`flush()` -> seed 6 categories -> `commit()`).

### Verification Status
- `pytest -v`: **18/18 tests passed** (including Alembic migration creating all 6 tables, DB `CHECK` constraints, JWT expiry/isolation, and production secret validation).

---

## Module 3 — Categories, Expenses & Income CRUD APIs + Frontend Contract

### Review Scope
- `backend/app/schemas/category.py`, `backend/app/schemas/transaction.py`
- `backend/app/repositories/category_repository.py`, `backend/app/repositories/transaction_repository.py`
- `backend/app/services/category_service.py`, `backend/app/services/transaction_service.py`
- `backend/app/api/v1/categories.py`, `expenses.py`, `income.py`
- `frontend/src/services/api.js`
- `backend/tests/test_categories_expenses_income.py`

### Findings & Fixes

1. **Pydantic `Decimal` JSON Serialization Mismatch with Frontend (Fixed upfront)**
   - **Finding:** Pydantic v2 serializes `Decimal` as a JSON string by default, whereas React components (`ReportsPage.jsx`, Recharts) expect numeric amounts (`number.toFixed(2)`).
   - **Fix:** Kept `Decimal` + `Numeric(12, 2)` for validation and PostgreSQL accuracy, and applied `PlainSerializer(lambda v: float(v))` (`JsonFloat`) on response schemas (`TC-BE-18`).

2. **FastAPI `422` Validation Error Formatting in Frontend `api.js` (Fixed)**
   - **Finding:** FastAPI returns `422` errors as an array (`detail: [{ msg: "..." }]`), which previously fell back to raw `JSON.stringify(detail)` in UI alerts.
   - **Fix:** Updated `frontend/src/services/api.js` to flatten FastAPI validation arrays into clean human-readable messages.

3. **Shared Query & Ownership Pattern**
   - `TransactionRepository.list_paginated()` eliminates duplication across Expenses and Income pagination/search/filtering.
   - Every lookup, category attachment, update, and delete scopes strictly by `user_id` and verifies matching category `type` (`'expense'` vs `'income'`).

### Verification Status
- Backend `pytest -v`: **26/26 tests passed** (18 from Module 2 + 8 new Module 3 positive/negative/boundary/security specs).

---

## Module 4 — Budgets, Notifications, Dashboard & Reports Backend

### Review Scope
- `backend/app/schemas/budget.py`, `notification.py`, `report.py`
- `backend/app/repositories/budget_repository.py`, `notification_repository.py`
- `backend/app/services/budget_service.py`, `notification_service.py`, `report_service.py`
- `backend/app/api/v1/budgets.py`, `notifications.py`, `reports.py`
- `backend/tests/test_budgets_reports_notifications.py`

### Findings & Fixes

1. **SQL `NULL` Matching for Overall Monthly Budgets (`budget_repository.py`)**
   - **Finding:** Comparing `Budget.category_id == None` with standard equality in SQL yields `UNKNOWN` instead of `IS NULL`, which would fail to match overall budgets during upsert.
   - **Fix:** Explicitly branched `Budget.category_id.is_(None)` when `category_id is None` in `get_for_upsert()`, verified by `TC-BE-23`/`TC-BE-24`.

2. **Query Efficiency & N+1 Prevention**
   - `BudgetRepository.get_month_expense_totals()` aggregates monthly spending in a single `GROUP BY category_id` query instead of querying per budget.
   - `ReportService` eager-loads `category` via `joinedload()` to avoid N+1 queries when building category breakdowns and recent transaction lists. *(Scale note: for very large multi-year datasets, `monthly_series` can later be moved to SQL `GROUP BY`.)*

3. **Strict User Data Isolation**
   - Budgets, notifications, dashboard totals, and filtered reports all enforce `user_id == current_user.id` at the query layer (`TC-BE-27`).

### Verification Status
- Backend `pytest -v`: **31/31 tests passed**.

---

## Module 5 — AI Financial Insights Service & Evaluation Suite

### Review Scope
- `backend/app/core/config.py`, `backend/app/schemas/ai.py`
- `backend/app/services/ai_insights_service.py`, `backend/app/api/v1/ai.py`
- `frontend/src/pages/DashboardPage.jsx`, `frontend/src/services/financeService.js`, `localStore.js`
- `backend/tests/test_ai_insights.py`

### Findings & Security Checks

1. **API Key & PII Protection**
   - `AI_API_KEY` is passed via `x-goog-api-key` HTTP header rather than query parameters so keys never appear in proxy/HTTP URL logs.
   - `_build_anonymized_snapshot()` strips `user_id`, `email`, `full_name`, and raw transaction `description`/`source` strings before sending aggregates to Gemini (`TC-AI-02`).

2. **Output Validation & Read-Only Safety**
   - All external AI JSON responses pass through `AiInsightsResponse` Pydantic validation; malformed or out-of-bounds responses automatically fall back to `_rule_based_insights()` (`TC-AI-03`, `TC-AI-04`).
   - `AiInsightsService` performs zero database writes (`TC-AI-06`).

3. **Empty-Data & Natural Language Coverage**
   - Zero-transaction users bypass external AI calls completely and receive safe onboarding guidance (`TC-AI-01`).
   - Interactive `Ask AI` form added to `DashboardPage.jsx` backed by `POST /api/v1/ai/ask`.

### Verification Status
- Backend `pytest -v`: **37/37 tests passed** (including 6 AI evaluation cases).
- Frontend `vitest run`: **10/10 tests passed**.

---

## Module 6 — DevOps, QA Test Matrix, Git Hygiene & Deployment Readiness

### Review Scope
- `.gitignore`, `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`
- `.github/workflows/ci.yml`
- `TEST_PLAN.md`, `README.md`

### Findings & Security Checks

1. **Container Security & Non-Root Execution**
   - `backend/Dockerfile` runs under a dedicated non-root user (`appuser`) and executes `alembic upgrade head` before starting Uvicorn.
   - `frontend/Dockerfile` uses a multi-stage build (`node:22-alpine` -> `nginx:1.27-alpine`) so build tools and `node_modules` are excluded from the final runtime image.

2. **Secret Hygiene**
   - `.gitignore` explicitly excludes `.env`, `backend/.env`, `frontend/.env`, `.venv/`, `node_modules/`, `dist/`, and local `*.db` files while keeping `.env.example` templates tracked.
   - `docker-compose.yml` uses environment variable interpolation (`${...}`) without hardcoded production secrets.

3. **CI/CD Automation & QA Traceability**
   - `.github/workflows/ci.yml` automates backend `pytest`, frontend `vitest` + `vite build`, and `docker compose config -q` validation on pushes and PRs.
   - `TEST_PLAN.md` documents all **47 automated test cases** (`10` frontend + `37` backend/AI) with preconditions, steps, test data, expected/actual results, and Pass/Fail status.

### Final Verification Status
- Backend `pytest -v`: **37/37 passed** (`20.72s`)
- Frontend `vitest run`: **10/10 passed** (`9.83s`)
- Frontend `vite build`: **Succeeded** (`12.83s`, `dist/` generated)
- *(Note: Local `docker` CLI is not installed on this Windows host, so `docker compose` runtime execution was not run locally and is validated via GitHub Actions CI.)*

---

## Hardening & Scalability Pass (Steps 1–5)

All P0, P1, and P2 findings from the Senior Tech Lead Audit have been resolved:

1. **Step 1 — Cleanup & Config Safety:**
   - Removed leftover 0-byte starter files (`main.py`, `expenses.json`, `requirements.txt`, `expense_tracker/`, `tests/`).
   - Updated `Settings.validate_production_config()` to block default `DATABASE_URL` and wildcard `CORS_ORIGINS` in `APP_ENV=production`.
   - Restricted `frontend/src/services/financeService.js` (`isFallbackAllowed()`) so production builds never silently fall back to `localStorage`.

2. **Step 2 — DB Query, Index & Health Fixes:**
   - Rewrote `ReportService.get_dashboard_summary()` to use SQL `func.sum()`, `func.count()`, `GROUP BY`, and `LIMIT 6` instead of loading all rows into RAM.
   - Added SQL pagination (`page`, `page_size`) + `UNION ALL` to `ReportService.get_transaction_report()`.
   - Replaced `EXTRACT()` date filtering in `BudgetRepository` & `evaluate_budget_alerts_for_month` with index-friendly date bounds (`month_date_bounds`), and escaped SQL `LIKE` wildcards in `TransactionRepository`.
   - Upgraded `GET /health` to verify DB connectivity (`SELECT 1`, returns `503` on failure).

3. **Step 3 — Security Hardening:**
   - Added `slowapi` rate limiting on `/auth/register`, `/auth/login`, `/auth/refresh`, `/ai/insights`, and `/ai/ask`.
   - Tightened CORS methods/headers in `backend/app/main.py`.
   - Added 15-minute access tokens + 7-day refresh token rotation (`POST /auth/refresh`) and server-side `jti` revocation (`POST /auth/logout`).
   - Added `AbortController` 10s request timeout + silent token refresh in `frontend/src/services/api.js`.

4. **Step 4 — Async & Concurrency:**
   - Migrated SQLAlchemy engine, repositories, services, and routers to `AsyncSession` (`psycopg` async + `aiosqlite` for tests) with explicit `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, and `DB_POOL_RECYCLE`.
   - Upgraded `AiInsightsService` to non-blocking `httpx.AsyncClient`.
   - Separated Alembic migrations into a `migrate` service in `docker-compose.yml` and configured `backend/Dockerfile` with 4 Gunicorn Uvicorn workers.

5. **Step 5 — Scale, Cache & Frontend Optimization:**
   - Added `CacheService` (`backend/app/core/cache.py`) with `redis.asyncio` support (in-memory TTL fallback when `REDIS_URL` is unset) for Dashboard summaries, AI insights, and token revocation.
   - Split `TransactionManager.jsx` into `hooks/useTransactions.js`, `TransactionTable.jsx`, and `TransactionFormDialog.jsx`.
   - Added `React.lazy()` + `Suspense` route splitting in `App.jsx`, reducing initial JS bundle from `695.30 kB` to `229.44 kB` (`72.67 kB` gzipped) with zero build warnings.
   - Added `gzip`, immutable `/assets/` caching, and security headers in `frontend/nginx.conf`.

### Final Post-Hardening Verification
- Backend `pytest -v`: **40/40 passed** (`29.58s`)
- Frontend `vitest run`: **10/10 passed** (`13.08s`)
- Frontend `vite build`: **Built cleanly** (`10.96s`, main chunk `229.44 kB`)

---

## Stage 2 — Auth & API Security Hardening

### Implemented
- **Password Reset Flow (`0002_password_reset_tokens`):**
  - Added `PasswordResetToken` model (`backend/app/models/password_reset.py`) storing SHA-256 `token_hash` only (never plaintext tokens), 15-min expiry, and `used_at` single-use enforcement.
  - Added `POST /api/v1/auth/forgot-password` (anti-enumeration identical `200` message; `dev_reset_token` omitted when `APP_ENV=production`) and `POST /api/v1/auth/reset-password` (rate-limited `5/min`, password strength enforced).
  - Added React [ForgotPasswordPage.jsx](file:///D:/Sithavan%20Project/expense-tracker/frontend/src/pages/ForgotPasswordPage.jsx) & [ResetPasswordPage.jsx](file:///D:/Sithavan%20Project/expense-tracker/frontend/src/pages/ResetPasswordPage.jsx).
- **HttpOnly Refresh Token Cookie & CSRF Check:**
  - `/auth/register`, `/auth/login`, and `/auth/refresh` set `et_refresh_token` (`HttpOnly`, `SameSite=lax`, `Secure` in production, `path=/api/v1/auth`).
  - Removed `refresh_token` storage from browser `localStorage` (`frontend/src/services/api.js` uses `credentials: 'include'`).
  - Added `_verify_cookie_origin()` CSRF check when refreshing via cookie and cleared cookie on `/auth/logout`.
- **Payload Size Limit & Security Headers (`backend/app/main.py`):**
  - Added 1 MB `MAX_REQUEST_BODY_BYTES` middleware (`413` on oversize payloads) plus `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Cache-Control: no-store` on `/api/v1/auth/*`.

### Bugs Caught & Fixed During Stage 2 Testing
1. **Cookie vs Explicit Refresh Token Precedence (`backend/app/api/v1/auth.py`):** `TestClient` kept the newer `et_refresh_token` cookie, which overrode an explicit old `payload.refresh_token` check (`TC-BE-14c`). Fixed to prioritize explicit `payload.refresh_token` when provided while using `HttpOnly` cookie for browser sessions.
2. **Lazy Route Selector Race in `app.test.jsx` (`TC-FE-11`):** Both `LoginPage` and lazy-loaded `ForgotPasswordPage` shared the label `Email Address`. Awaited `Forgot Password` heading before typing into the reset form.

### Verification Status
- Live PostgreSQL `alembic upgrade head`: **Applied `0002_password_reset_tokens` cleanly**.
- Backend `pytest -v`: **42/42 passed** (`38.73s`).
- Frontend `vitest run`: **11/11 passed** (`18.39s`).
- Frontend `vite build`: **Built cleanly** (`13.30s`, main chunk `231.22 kB`).

---

## Stage 3 — Concurrency, DB Integrity & Edge-Case Hardening

### Implemented
- **Budget Upsert Race Safeguard ([budget_repository.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/repositories/budget_repository.py), [budget.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/models/budget.py), [budget_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/budget_service.py)):**
  - Caught `IntegrityError` in `BudgetRepository.upsert()` -> rolled back -> idempotently re-fetched and updated existing row instead of failing with `500`.
- **Category Duplicate Creation Race Safeguard ([category_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/category_service.py)):**
  - Caught `IntegrityError` in `CategoryService.create_category()` -> rolled back -> raised `409 Conflict`.
- **Least-Privilege PostgreSQL Runtime Role ([create_app_role.sql](file:///D:/Sithavan%20Project/expense-tracker/backend/scripts/create_app_role.sql)):**
  - Added provisioning SQL script creating `expense_tracker_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`) with `SELECT, INSERT, UPDATE, DELETE` DML-only grants on the 7 application tables (no DDL permissions).
- **Concurrency & Edge-Case Tests ([conftest.py](file:///D:/Sithavan%20Project/expense-tracker/backend/tests/conftest.py), [test_concurrency_and_edge_cases.py](file:///D:/Sithavan%20Project/expense-tracker/backend/tests/test_concurrency_and_edge_cases.py)):**
  - Added `session_factory` fixture (per-request `AsyncSession` + SQLite `WAL` + `timeout=30`) and 7 concurrency/edge-case tests (`TC-CON-01..06`, `TC-EDGE-01..03`).

### Bugs Caught & Fixed During Stage 3 Testing
1. **Shared Test `AsyncSession` (`IllegalStateChangeError`):** Concurrent `asyncio.gather` HTTP requests shared one `db_session` instance. Switched concurrent tests to yield a fresh `AsyncSession` per request via `session_factory` matching production `get_db()`.
2. **Schema/Model Drift on `budgets` (`NULL` Category Partial Unique Index):** `0001_initial_schema.py` defined partial unique index `uq_budgets_user_overall_month` (`WHERE category_id IS NULL`), but [budget.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/models/budget.py) omitted it, allowing duplicate concurrent overall monthly budgets under `Base.metadata.create_all`. Synced `uq_budgets_user_overall_month` into `Budget.__table_args__`.
3. **Post-Rollback `MissingGreenlet` in `BudgetService.upsert_budget()`:** After catching concurrent `IntegrityError`, `await self.db.rollback()` expired the ORM `user` instance, causing `evaluate_budget_alerts_for_month()` to fail synchronously reloading `user.id`. Captured `user_id` upfront and called `await self.db.refresh(user)` before alert evaluation.

### Verification Status
- PostgreSQL `alembic current`: **`0002_password_reset_tokens (head)`** (contains `uq_budgets_user_overall_month`).
- Backend `pytest -v`: **49/49 passed** (`47.41s`).

---

## Stage 4, Stage 5 & Stage 6 — Static Scans, Benchmarks, Browser E2E & Readiness Docs

### Implemented & Fixed
- **Dependency Security Upgrades (`requirements.txt`, `requirements-dev.txt`, `frontend/package.json`):**
  - Upgraded `PyJWT` (`2.15.1`), `fastapi` (`0.168.3`), `starlette` (`1.10.0`), `python-dotenv` (`1.2.4`), `pytest` (`9.2.0`), `pip`, `setuptools` -> **0 CVEs** in `pip-audit`.
  - Upgraded `react-router-dom` -> **0 production vulnerabilities** in `npm audit --omit=dev` (6 dev-only advisories remain in `vite`/`vitest`/`esbuild`, excluded from production `dist/`).
- **Static Quality & Security Cleanups:**
  - Added `backend/pyproject.toml` (Ruff rules + `pytest-asyncio` `asyncio_default_fixture_loop_scope = "function"`).
  - Narrowed bare `except Exception` catches in [cache.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/core/cache.py) and [main.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/main.py), added explicit exception chaining (`from exc`) in [deps.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/api/deps.py), [auth_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/auth_service.py), and [category_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/category_service.py).
  - Updated [.github/workflows/ci.yml](file:///D:/Sithavan%20Project/expense-tracker/.github/workflows/ci.yml) to run `ruff`, `bandit -r app -ll`, and `npm audit --omit=dev --audit-level=high`.
- **Windows Uvicorn Event-Loop Fix ([run.py](file:///D:/Sithavan%20Project/expense-tracker/backend/run.py), [start-dev.mjs](file:///D:/Sithavan%20Project/expense-tracker/start-dev.mjs)):**
  - Stage 5 live testing revealed that running `uvicorn` directly without `--reload` on Windows created `ProactorEventLoop` before `app/__init__.py`, failing async `psycopg` DB calls with `InterfaceError` (`503`). Created `backend/run.py` to enforce `WindowsSelectorEventLoopPolicy()` prior to `uvicorn.run()` and updated `start-dev.mjs`.
- **Audit & Operations Documentation:**
  - Created [SECURITY_AUDIT.md](file:///D:/Sithavan%20Project/expense-tracker/SECURITY_AUDIT.md), [TEST_REPORT.md](file:///D:/Sithavan%20Project/expense-tracker/TEST_REPORT.md), and [PRODUCTION_READINESS.md](file:///D:/Sithavan%20Project/expense-tracker/PRODUCTION_READINESS.md).

### Final Post-Stage-6 Verification Status
- `ruff check app tests alembic run.py`: **All checks passed** (`0` issues).
- `bandit -r app`: **No issues identified** (`0` High/Medium/Low).
- `pip-audit`: **No known vulnerabilities found**.
- `npm audit --omit=dev`: **0 vulnerabilities** (`51` prod dependencies).
- Backend `pytest -v`: **49/49 passed** (`41.83s`).
- Frontend `vitest run`: **11/11 passed** (`14.92s`) & `vite build` clean (`24.35s`).
- Live PostgreSQL Load Benchmark: **330/330 requests passed** (`0` errors, `~48.5–63.1 RPS` single worker).
- Browser E2E (`http://localhost:5173`): **7/7 steps passed** with Postgres persistence verified and test user cleaned (`CLEANED: 1`).

---

## Final Go-Live Infrastructure & Security Additions (Items 2, 3, 4)

- **HTTPS / TLS Proxy & Production Compose ([deploy/nginx-https.conf](file:///D:/Sithavan%20Project/expense-tracker/deploy/nginx-https.conf), [frontend/nginx.conf](file:///D:/Sithavan%20Project/expense-tracker/frontend/nginx.conf), [docker-compose.prod.yml](file:///D:/Sithavan%20Project/expense-tracker/docker-compose.prod.yml)):**
  - Added `deploy/nginx-https.conf` with HTTP -> HTTPS 301 redirect, TLSv1.2/1.3, HSTS, `X-Forwarded-Proto https` + `Origin` passthrough, and `client_max_body_size 2m`.
  - Added `/health` reverse proxy and `client_max_body_size 2m` to [frontend/nginx.conf](file:///D:/Sithavan%20Project/expense-tracker/frontend/nginx.conf), plus `docker-compose.prod.yml` overlay (`APP_ENV=production`, internal-only DB/Redis ports, TLS cert mount).
- **Least-Privilege PostgreSQL Runtime Role ([create_app_role.sql](file:///D:/Sithavan%20Project/expense-tracker/backend/scripts/create_app_role.sql)):**
  - Provisioned `expense_tracker_app` on live local PostgreSQL `expense_tracker` DB with DML + sequence `USAGE, SELECT` grants and verified `SELECT COUNT(*) FROM users` succeeds (`0` rows) while `CREATE TABLE` is rejected with `InsufficientPrivilege`.
- **SMTP Transactional Password Reset ([email_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/email_service.py), [config.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/core/config.py), [auth_service.py](file:///D:/Sithavan%20Project/expense-tracker/backend/app/services/auth_service.py)):**
  - Added async `EmailService.send_password_reset_email()` (`smtplib` + `STARTTLS` via `asyncio.to_thread`), HTML-escaped template (`html.escape`), and graceful SMTP outage tolerance (`TC-BE-14g`, `TC-BE-14h`).

### Final Verification After Additions
- `ruff check app tests alembic run.py`: **All checks passed** (`0` issues).
- `bandit -r app`: **No issues identified** across `3,051` LOC.
- Backend `pytest -v`: **51/51 passed** (`37.25s`).
