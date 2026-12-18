# Production Readiness Audit — Expense Tracker

**Date:** 2026-12-18  
**Project Path:** `D:\Sithavan Project\expense-tracker`

---

## 1. Phase 13 Verification Checklist

| # | Check Item | Status | Evidence / Notes |
| --- | --- | --- | --- |
| 1 | New user registration works with strong password & category seeding | **PASS** | Verified in `TC-BE-01`, `TC-FE-08`, and live Browser E2E + PostgreSQL. |
| 2 | Secure login works (`bcrypt` + JWT + `HttpOnly` refresh cookie) | **PASS** | Verified in `TC-BE-02`, `TC-BE-14c`, `TC-BE-14f`. |
| 3 | Logout revokes refresh/access `jti` and clears cookie | **PASS** | Verified in `TC-BE-14c`, `TC-BE-14f`, and Browser E2E Sign Out. |
| 4 | Frontend & API protected routes secured | **PASS** | Verified in `TC-BE-11`, `TC-FE-07`, and direct `/dashboard` unauth redirect test. |
| 5 | All API authorization & ownership checks working | **PASS** | Verified across `TC-BE-12`, `TC-BE-22`, `TC-BE-27` (zero IDOR). |
| 6 | User data isolation enforced in DB queries | **PASS** | Every repository query scopes by `user_id == current_user.id`. |
| 7 | CRUD operations (Categories, Expenses, Income, Budgets, Profile) | **PASS** | Verified in `TC-BE-15..27`, Browser E2E, and `TC-CON-05..06`. |
| 8 | Financial calculations use exact decimal math & month boundaries | **PASS** | `Numeric(12, 2)` / `Decimal`; `TC-EDGE-01..02` verified `0.10 + 0.20 == 0.30`. |
| 9 | Database transactions & concurrent upserts reliable | **PASS** | `TC-CON-01..06` verified after fixing `uq_budgets_user_overall_month` & `refresh(user)`. |
| 10 | Frontend buttons & forms validated | **PASS** | Verified across `11/11` Vitest tests + Browser E2E smoke test. |
| 11 | Errors handled without stack-trace/secret leaks | **PASS** | Global exception handler + sanitized AI error paths (`TC-AI-04`). |
| 12 | Automated test suites passing | **PASS** | Backend `51/51` pytest + Frontend `11/11` Vitest + clean `vite build`. |
| 13 | Static security & production dependency scans passing | **PASS** | `ruff`: 0, `bandit`: 0, `pip-audit`: 0 CVEs, `npm audit --omit=dev`: 0 CVEs. |
| 14 | Application-level TLS/Nginx, least-privilege DB role & SMTP password reset | **PASS (Code/Configs & Local Role)** / **NEEDS REVIEW (Cloud Host Wiring)** | Added `deploy/nginx-https.conf`, `docker-compose.prod.yml`, `EmailService` SMTP (`TC-BE-14g..h`), and provisioned `expense_tracker_app` role on local PostgreSQL (`DDL_BLOCKED: True`). Cloud host still requires real SSL certs, `APP_ENV=production` + `REDIS_URL` + `SMTP_*` values, and updating runtime `DATABASE_URL` password. |
| 15 | Backup, restore & rollback runbook | **PASS** (Documented) / **NOT TESTED** (Live Restore Drill) | Documented below; operator must run periodic restore test on target host. |
| 16 | Multi-container Docker Compose runtime & 2,000-user load target | **NOT TESTED** | Local Docker CLI unavailable (`nginx`/`gunicorn` compose stack tested in CI config only). Local benchmark verified 25-concurrent requests (`~50–63 RPS` single worker). |

### Overall Deployment Verdict
- **Local / Staging Deployment:** **READY** (live PostgreSQL + migrations + API + React frontend all verified end-to-end).
- **Public Internet Production Launch:** **CONDITIONAL (`NEEDS REVIEW` items 14–16)** — code and database are hardened, **finish the 5 Production Go-Live Ops steps below** before opening to public users on the internet.

---

## 2. Production Go-Live Operations Checklist

1. **Set Production `.env` Secrets (never commit `.env`):**
   - `APP_ENV=production`
   - `CORS_ORIGINS=https://your-domain.com` (exact HTTPS origins only; never `*`)
   - `JWT_SECRET_KEY=<new-64-char-hex-secret>`
   - `DATABASE_URL=postgresql+psycopg://expense_tracker_app:<STRONG_PW>@<DB_HOST>:5432/expense_tracker`
   - `REDIS_URL=redis://:<REDIS_PW>@<REDIS_HOST>:6379/0` *(required when running multiple Gunicorn workers)*
2. **Provision Least-Privilege Database Role:**
   - Run migrations using the admin/migration owner (`alembic upgrade head`).
   - Execute [create_app_role.sql](file:///D:/Sithavan%20Project/expense-tracker/backend/scripts/create_app_role.sql) after replacing `CHANGE_STRONG_APP_PASSWORD`, then point the runtime API `DATABASE_URL` to `expense_tracker_app`.
3. **Terminate HTTPS / TLS at Edge Proxy:**
   - Place Nginx / Cloudflare / managed Load Balancer in front of `frontend` + `backend` (`https://`), forwarding `Origin` and `X-Forwarded-Proto: https` headers so `et_refresh_token` sets `Secure=True`.
4. **Integrate Email Delivery for `forgot-password`:**
   - Wire an SMTP or transactional email provider (AWS SES / Resend / Postmark) inside `AuthService.request_password_reset()` before relying on self-service password resets in production (`dev_reset_token` is disabled in `production`).
5. **Run Full-Stack Smoke Check on Target Cloud Host:**
   - Verify `GET /health` -> `200 OK`, verify Docker Compose (`docker compose up --build -d`), and test backup/restore once on staging data.

---

## 3. Database Backup & Restore Procedure

### Automated Daily Backup (`pg_dump`)
Run on a cron/scheduled job (retain minimum 7–30 encrypted daily snapshots off-host):
```bash
pg_dump --format=custom --no-owner --no-privileges \
  --dbname="postgresql://postgres:<ADMIN_PW>@<DB_HOST>:5432/expense_tracker" \
  --file="/backups/expense_tracker_$(date +%F_%H%M).dump"
```

### Restore Verification / Recovery (`pg_restore`)
```bash
# 1. Create a fresh target database (or staging DB for restore drills)
createdb -h <DB_HOST> -U postgres expense_tracker_restore

# 2. Restore backup dump
pg_restore --no-owner --no-privileges --clean --if-exists \
  --dbname="postgresql://postgres:<ADMIN_PW>@<DB_HOST>:5432/expense_tracker_restore" \
  /backups/expense_tracker_YYYY-MM-DD_HHMM.dump

# 3. Verify Alembic revision & row counts
alembic current
```

---

## 4. Monitoring, Logging & Alerting

- **Health Probe Endpoint:** Configure load balancer / uptime monitor to poll `GET /health` every `30s`. It executes `SELECT 1` against PostgreSQL and returns `200 OK` when healthy or `503 Service Unavailable` when DB connectivity drops.
- **Structured Application Logs:** Backend writes structured logs (`expense_tracker` logger) to `stdout` covering auth events, rate-limit triggers, DB health errors, and `Unhandled server error` stack traces without leaking passwords, JWTs, or API keys. Forward container `stdout`/`stderr` to CloudWatch / Datadog / Grafana Loki.
- **Recommended Alert Rules:**
  - Alert if `GET /health` returns non-200 for `>= 2` consecutive checks.
  - Alert on any spike in HTTP `5xx` responses or Postgres connection pool exhaustion (`QueuePool limit` timeouts).

---

## 5. Deployment Rollback Strategy

1. **Application Rollback (Zero Schema Change):** Re-deploy previous immutable Docker image tag / Git release commit (`docker compose pull && docker compose up -d --no-deps backend frontend`) and confirm `GET /health == 200`.
2. **Schema + App Rollback (Migration Reversal):**
   - Stop new write traffic (maintenance page / reverse proxy switch).
   - If the failed release added a backward-compatible migration only, run `alembic downgrade -1` from the matching release container **before** rolling back the app image.
   - If destructive data change occurred, restore the pre-deploy `pg_dump` snapshot via Section 3 and re-deploy the previous application tag.
