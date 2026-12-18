# Automated, Security, Load & E2E Test Report — Expense Tracker

**Execution Date:** 2026-12-18  
**Environment:** Windows 11, Python `3.11.9`, Node `v26.13.1`, PostgreSQL `16` (`localhost:5432`, DB `expense_tracker`).

---

## 1. Test Execution Summary

| Suite / Check | Scope | Latest Result | Notes |
| --- | --- | --- | --- |
| Backend Automated Suite (`pytest -v`) | Unit, API, Auth, DB constraints, Alembic, AI eval, Concurrency, Edge Cases & SMTP Reset | **51/51 PASSED** (`37.25s`) | Re-run after adding `EmailService` & `TC-BE-14g..14h`; `pytest` `9.2.0`. |
| Frontend Unit & Integration (`vitest run`) | Validators, Landing, Route Guard, Register, Duplicate/Error checks, Forgot/Reset Password | **11/11 PASSED** (`14.92s`) | Executed after `react-router-dom` upgrade + timeout calibration. |
| Frontend Production Build (`npm run build`) | Vite bundle & lazy code splitting | **PASSED** (`24.35s`) | Main chunk `248.18 kB` (`79.17 kB` gzip); `DashboardPage` split into `420.76 kB` lazy chunk. |
| Backend Lint (`ruff check app tests alembic run.py`) | Style, unused imports, exception chaining, `BLE001`, Python 3.11 | **PASSED** (`0` issues) | Clean after fixing `B904`, `I001`, `BLE001`, `F401`. |
| Backend Static Security (`bandit -r app`) | AST security scan across `3,051` LOC | **PASSED** (`0` High/Medium/Low) | 1 explicitly justified suppression (`# nosec B105` boolean return key `password_reset`). |
| Python Dependency Audit (`pip-audit`) | Installed backend venv packages | **PASSED** (`0` known CVEs) | Re-verified after upgrading `PyJWT`, `fastapi`, `starlette`, `python-dotenv`, `pytest`, `pip`, `setuptools`. |
| Frontend Prod Dependency Audit (`npm audit --omit=dev`) | `51` production runtime dependencies | **PASSED** (`0` vulnerabilities) | Re-verified after upgrading `react-router-dom`. *(Dev tooling `vite`/`vitest`/`esbuild` still reports 6 dev-only advisories; not bundled in prod.)* |
| Live PostgreSQL Migrations (`alembic upgrade head`) | Real Postgres DB schema (`7` tables) | **PASSED** | `0001_initial_schema` & `0002_password_reset_tokens` applied cleanly on `expense_tracker`. |
| Live API + Postgres Load Benchmark | Single Uvicorn worker (`run.py`) + PostgreSQL (`330` concurrent requests) | **330/330 PASSED** (`0` errors) | See Section 2 for exact latencies & RPS. |
| Browser E2E Smoke Test (`http://localhost:5173`) | Landing -> Register -> Income -> Expense -> Budget -> Dashboard -> Logout -> Route Guard | **7/7 Steps PASSED** (`0` HTTP >=400 / console errors) | Verified real persistence in PostgreSQL `(1 income, 1 expense, 1 budget)` & cleaned up E2E user afterward. |
| Docker Compose Multi-Container Runtime | Live `docker compose up` across Postgres + Redis + API + Nginx | **NOT TESTED** | `docker` CLI not installed on this local Windows machine; config validation runs in GitHub Actions CI. |

---

## 2. Live PostgreSQL Load Benchmark Results

Measured with [load_benchmark.py](file:///C:/Users/sitha/.gemini/antigravity/brain/84116a5e-6c16-4fdd-8fc5-a5d55154a928/scratch/load_benchmark.py) against **1 Uvicorn worker** (`backend/run.py --port 8012`) + **live PostgreSQL `expense_tracker`** (temporary benchmark user cleaned up after completion):

| Scenario | Requests | Concurrency | Status Counts | Throughput (RPS) | Min (ms) | p50 (ms) | p95 (ms) | Max (ms) |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `GET /health` | 100 | 25 | `200`: 100 | 58.16 | 75.13 | 295.56 | 905.10 | 1588.35 |
| `GET /api/v1/reports/dashboard` | 100 | 25 | `200`: 100 | 59.17 | 67.88 | 294.26 | 959.65 | 1270.36 |
| `GET /api/v1/expenses?page=1&page_size=20` | 100 | 25 | `200`: 100 | 48.51 | 78.46 | 371.89 | 1093.22 | 1890.41 |
| `POST /api/v1/expenses` | 30 | 10 | `201`: 30 | 63.10 | 58.88 | 106.85 | 240.98 | 314.96 |

**Interpretation (Evidence-Based):**
- On a single local Windows Uvicorn worker with in-memory cache and real PostgreSQL I/O, the API handled 25 concurrent requests (`330` total requests) with **0% error rate**.
- **2,000+ concurrent user scale claim is NOT yet load-tested:** Scaling beyond ~50–60 RPS per single worker requires multi-worker deployment (e.g., Docker `4` Gunicorn workers + Redis shared cache + external connection pooling like PgBouncer if scaling horizontally), which has not been load-tested yet.

---

## 3. Browser End-to-End Smoke Test (Stage 5)

Executed via live Vite dev server (`http://localhost:5173`) + live FastAPI (`http://127.0.0.1:8000`) + PostgreSQL `expense_tracker`:
- `visited_origins` host-verified: `http://localhost:5173` (`blocked_origins`: `none`).
1. Registered `e2e_user_stage5@example.com` via `/register` -> saw `"Account created! Welcome to Expense Tracker."` and Dashboard empty state.
2. Added Income (`$5,000.00`, `E2E Salary`) on `/income` -> persisted in Postgres & rendered in Income Ledger.
3. Added Expense (`-$250.00`, `E2E Lunch`) on `/expenses` -> persisted in Postgres & rendered in Expense Ledger.
4. Saved Overall Monthly Budget (`$1,000.00` for `2026-12`) on `/budget` -> rendered `25% used`, `Spent: $250.00`, `Remaining: $750.00`.
5. Verified Dashboard totals (`Total Income: $5,000.00`, `Total Expenses: $250.00`, `Net Balance: $4,750.00`, `Transactions: 2`, AI rule-based summary).
6. Verified PostgreSQL row counts `(1 income, 1 expense, 1 budget)` and removed temporary test user cleanly (`CLEANED: 1`).
7. Signed out and verified direct navigation to `/dashboard` redirects unauthenticated users back to `/login`.

---

## 4. Per-Test-Case Traceability (Stages 2–3 Additions)

*(Core TC-BE-01..27, TC-AI-01..06, TC-FE-01..10 remain documented in [TEST_PLAN.md](file:///D:/Sithavan%20Project/expense-tracker/TEST_PLAN.md).)*

| Test ID | Scenario | Expected | Actual Result | Status |
| --- | --- | --- | --- | --- |
| `TC-BE-14e` | Password reset token single-use, 15m expiry, anti-enumeration | Identical 200 on unknown email; token rejected after reuse or expiry | Passed (`pytest -v`) | PASS |
| `TC-BE-14f` | `HttpOnly` refresh cookie + CSRF Origin check + 1 MB limit + headers | Bad Origin blocked `403`, >1 MB blocked `413`, security headers present | Passed (`pytest -v`) | PASS |
| `TC-FE-11` | Forgot Password & Reset Password UI flow | Request token & reset password succeed and navigate cleanly | Passed (`vitest run`) | PASS |
| `TC-CON-01` | Concurrent duplicate registration race | Exactly 1 `201`, others `409`, zero `500` | Passed (`pytest -v`) | PASS |
| `TC-CON-02` | 5 concurrent distinct registrations | All `201` with 5 unique user IDs | Passed (`pytest -v`) | PASS |
| `TC-CON-04` | Concurrent overall monthly budget upserts (`category_id=None`) | Zero `500`, single budget row persisted (`uq_budgets_user_overall_month`) | Passed (`pytest -v`) | PASS |
| `TC-CON-05` | Concurrent duplicate category creation | Exactly 1 `201`, others `409` | Passed (`pytest -v`) | PASS |
| `TC-CON-06` | 6 concurrent expense writes (`25.50` each) against budget | Exact budget `spent=153.0`, `remaining=847.0` | Passed (`pytest -v`) | PASS |
| `TC-EDGE-01..03` | `0.10 + 0.20 == 0.30`, `2025-12-31` vs `2026-01-01`, `/health` DB down `503` | Exact decimal math, month isolation, `/health` returns `503` | Passed (`pytest -v`) | PASS |
| `TC-BE-14g..14h` | SMTP password reset dispatch (`APP_ENV=production` hides `dev_reset_token`, HTML escape) & SMTP outage tolerance | Email sent over `STARTTLS`, token resets password, outage returns safe `200` | Passed (`pytest -v`) | PASS |
| `DB-ROLE-01` | Least-privilege PostgreSQL role `expense_tracker_app` | `SELECT` succeeds, `CREATE TABLE` raises `InsufficientPrivilege` | Verified live on `expense_tracker` DB (`DML_SELECT_OK_USER_COUNT: 0`, `DDL_BLOCKED: True`) | PASS |
