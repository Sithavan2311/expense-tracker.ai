# Security Audit Report — Expense Tracker

**Project:** Expense Tracker (`D:\Sithavan Project\expense-tracker`)  
**Audit Date:** 2026-12-18  
**Methodology:** Code inspection, OWASP Top 10 checklist, automated security unit/integration tests, Bandit (`1.9.4`), Ruff (`0.17.8`), `pip-audit` (`2.10.1`), and `npm audit`.

> Note: Security is never declared "100% secure." This report separates controls that are **implemented and verified**, **implemented but requiring production infra**, and **remaining risks**.

---

## 1. Security Architecture Summary

- **Authentication & Passwords:**
  - `bcrypt` password hashing via `hash_password()` and constant-time `verify_password()` (`backend/app/core/security.py`). Never stores or returns `password_hash`.
  - Strong password policy enforced on backend (`schemas/user.py`) and frontend (`utils/validators.js`): min 8 chars, uppercase, lowercase, digit, special character.
  - Short-lived **15-minute** access JWT (`type=access`, HS256) in memory/`localStorage` (`expense_tracker_jwt_token`) paired with rotating **7-day** refresh token (`type=refresh`) delivered via `HttpOnly; SameSite=lax` cookie (`et_refresh_token`, `path=/api/v1/auth`, `Secure=True` when `APP_ENV=production`).
  - Logout (`POST /api/v1/auth/logout`) revokes `jti` on server (`CacheService.revoke_token`) and clears `et_refresh_token` cookie.
  - CSRF protection on cookie refresh (`_verify_cookie_origin()` checks `Origin` / `Referer` against `CORS_ORIGINS` allow-list).
- **Password Reset (`password_reset_tokens`):**
  - Cryptographically random URL-safe token (`secrets.token_urlsafe(32)`) stored only as **SHA-256 hex digest** (`token_hash`), 15-minute expiry, single-use `used_at` timestamp.
  - Anti-enumeration identical `200 OK` message for existing vs non-existent emails; `dev_reset_token` omitted when `APP_ENV=production`.
- **Authorization & Data Isolation:**
  - Deny-by-default on all `/categories`, `/expenses`, `/income`, `/budgets`, `/notifications`, `/reports`, `/users/me`, `/ai` routes via `Depends(get_current_user)`.
  - Every repository query filters strictly by `user_id == current_user.id`, preventing IDOR across users.
- **API & HTTP Hardening:**
  - `slowapi` rate limiting on `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/forgot-password`, `/auth/reset-password`, `/ai/insights`, `/ai/ask`.
  - Request body limit `MAX_REQUEST_BODY_BYTES = 1,048,576` (1 MB) returning `413` on oversized payloads (`backend/app/main.py`).
  - Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Cache-Control: no-store` on `/api/v1/auth*`).
  - Unhandled exception handler returns generic `500` JSON without stack traces or internal secrets.
- **Database Integrity & Least Privilege:**
  - Parameterized SQLAlchemy ORM queries; `LIKE` wildcard escaping in `TransactionRepository`.
  - Financial amounts use `Numeric(12, 2)` / `Decimal` on backend + PostgreSQL `CHECK (amount > 0)` constraints.
  - Composite unique constraints + partial unique index `uq_budgets_user_overall_month` (`WHERE category_id IS NULL`) prevent duplicate concurrent records.
  - Least-privilege runtime DB role script (`backend/scripts/create_app_role.sql`) grants DML only (`SELECT, INSERT, UPDATE, DELETE`) with `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`.
- **AI Privacy:**
  - `AiInsightsService` transmits only anonymized aggregate metrics (no `user_id`, email, name, or descriptions/sources), passes API key via `x-goog-api-key` header, validates output with Pydantic, and cannot mutate database tables.

---

## 2. OWASP Top 10 Checklist

| OWASP Category | Control Status | Evidence |
| --- | --- | --- |
| A01 Broken Access Control | Verified | Ownership checks in all repositories (`TC-BE-12`, `TC-BE-22`, `TC-BE-27`); `/dashboard` redirects to `/login` when unauthenticated (`TC-FE-07`, Browser E2E). |
| A02 Cryptographic Failures | Verified | `bcrypt` password hashing, `secrets` + SHA-256 reset tokens, minimum 32-char `JWT_SECRET_KEY` enforced in production (`TC-BE-14`). HTTPS required at reverse proxy in prod. |
| A03 Injection | Verified | SQLAlchemy parameterized queries, Pydantic validation, React auto-escaping (no `dangerouslySetInnerHTML`); SQLi payloads stored safely as literal strings (`TC-BE-22`). |
| A04 Insecure Design | Verified | Concurrent duplicate registration/category (`409`), idempotent budget upsert (`uq_budgets_user_overall_month`), atomic reset consumption, read-only AI. |
| A05 Security Misconfiguration | Verified | Production startup rejects default secrets, default DB placeholder URLs, and wildcard `CORS_ORIGINS` (`TC-BE-14`, `TC-BE-14b`); security headers & size cap middleware enabled. |
| A06 Vulnerable Components | Mitigated (Prod) / Partial (Dev) | Python `pip-audit`: **0 CVEs** after upgrading `PyJWT 2.15.1`, `fastapi 0.168.3`, `starlette 1.10.0`, `python-dotenv 1.2.4`. Frontend `npm audit --omit=dev`: **0 CVEs** across 51 prod packages after `react-router-dom` upgrade. Dev tools (`vite`/`vitest`/`esbuild`) still flag 6 dev-only advisories (not shipped in prod `dist/`). |
| A07 Auth & Identification Failures | Verified | Password policy, rate limiting (`TC-BE-14d`), `HttpOnly` refresh token rotation & `jti` revocation (`TC-BE-14c`, `TC-BE-14f`). |
| A08 Software & Data Integrity | Verified | Alembic migrations (`0001`, `0002`), pinned `requirements.txt`, GitHub Actions CI running lint, Bandit, npm audit, pytest, vitest, and build. |
| A09 Logging & Monitoring Failures | Verified (App) / Infra Needed | Structured request/auth/error logging without secret values; `/health` probes PostgreSQL (`SELECT 1`). External log aggregation/alerting is infrastructure-level (`NEEDS REVIEW`). |
| A10 SSRF | Verified | Only outbound HTTP call is `AiInsightsService` to fixed Google Gemini API base endpoint; no user-controlled URL fetching. |

---

## 3. Vulnerabilities & Defects Discovered and Fixed

1. **Refresh Token in `localStorage` & Missing Password Reset (Stage 2):** Moved refresh token to `HttpOnly; SameSite=lax` cookie with CSRF `Origin`/`Referer` verification and added hashed single-use password reset (`0002_password_reset_tokens`).
2. **Overall Monthly Budget Partial Index Drift (Stage 3):** `Budget` ORM model lacked `uq_budgets_user_overall_month` (`WHERE category_id IS NULL`), allowing concurrent duplicate overall budgets under `create_all`; synced model with `0001_initial_schema.py`.
3. **Post-Rollback `MissingGreenlet` in `BudgetService` (Stage 3):** Caught `IntegrityError` rollback expired `user`, triggering lazy reload error; fixed via `await self.db.refresh(user)`.
4. **Known Package CVEs Discovered by Audits (Stage 4):**
   - Fixed `pip-audit` CVEs in `PyJWT` (`2.10.1` -> `2.15.1`), `starlette`/`fastapi` (`0.41.3`/`0.115.6` -> `1.10.0`/`0.168.3`), `python-dotenv` (`1.0.1` -> `1.2.4`), `pytest` (`8.3.4` -> `9.2.0`), `pip`, `setuptools` (**0 Python CVEs remaining**).
   - Fixed `npm audit --omit=dev` moderate/high advisories in `react-router-dom` (**0 production JS CVEs remaining**).
5. **Windows `uvicorn` Event-Loop `InterfaceError` (Stage 5):** Running `uvicorn` directly without `--reload` on Windows created `ProactorEventLoop` before `app/__init__.py`, failing `psycopg` async DB probes with `503`. Fixed via `backend/run.py` + `start-dev.mjs`.

---

4. **Remaining Risks & Cloud Host Wiring:**
   - Local `expense_tracker_app` role is verified (`SELECT` OK, `CREATE TABLE` blocked); cloud host must set `ALTER ROLE expense_tracker_app WITH PASSWORD '...'` and point runtime `.env` `DATABASE_URL` to it.
   - `EmailService` SMTP password reset dispatch is implemented & tested (`TC-BE-14g..14h`); live delivery requires setting `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `FRONTEND_URL` in production `.env`.
   - `deploy/nginx-https.conf` & `docker-compose.prod.yml` provide TLS 1.2/1.3 + HSTS configuration; live TLS certificates (e.g., Let's Encrypt) must be provisioned on the public domain host.
   - Multi-worker production setups require `REDIS_URL` configured for shared `jti` revocation and rate limiting.
