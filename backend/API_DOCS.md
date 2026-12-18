# Expense Tracker REST API Documentation

Base URL: `http://localhost:8000`

---

## 1. Health Check
- **Method & Endpoint:** `GET /health`
- **Auth:** Public
- **Response (`200 OK`):**
  ```json
  { "status": "ok", "service": "Expense Tracker API" }
  ```

---

## 2. Register User
- **Method & Endpoint:** `POST /api/v1/auth/register`
- **Auth:** Public
- **Request Body:**
  ```json
  {
    "full_name": "Sithavan Kumar",
    "email": "sithavan@example.com",
    "password": "Password@123"
  }
  ```
- **Validation Conditions:**
  - `full_name`: trimmed, 2–100 chars.
  - `email`: valid email format, normalized lowercase, must be unique.
  - `password`: 8–128 chars; must contain uppercase, lowercase, digit, and special character.
- **Response (`201 Created`):**
  ```json
  {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "user": {
      "id": "<uuid>",
      "full_name": "Sithavan Kumar",
      "email": "sithavan@example.com",
      "currency": "USD",
      "monthly_budget_alert_pct": 80,
      "is_active": true,
      "created_at": "2026-12-18T00:00:00Z",
      "updated_at": "2026-12-18T00:00:00Z"
    }
  }
  ```
- **Error Responses:**
  - `409 Conflict`: `{"detail": "An account with this email already exists."}`
  - `422 Unprocessable Entity`: Invalid email, weak password, or invalid name length.

---

## 3. Login User
- **Method & Endpoint:** `POST /api/v1/auth/login`
- **Auth:** Public
- **Request Body:**
  ```json
  {
    "email": "sithavan@example.com",
    "password": "Password@123"
  }
  ```
- **Validation Conditions:** Valid email format; non-empty password.
- **Response (`200 OK`):** Same `AuthResponse` structure as Register.
- **Error Responses:**
  - `401 Unauthorized`: `{"detail": "Invalid email or password."}`
  - `403 Forbidden`: `{"detail": "User account is inactive."}`
  - `422 Unprocessable Entity`: Invalid email format or missing fields.

---

## 4. Get Current User Profile
- **Method & Endpoint:** `GET /api/v1/users/me`
- **Auth:** `Authorization: Bearer <jwt>`
- **Response (`200 OK`):** `UserResponse` object (never includes `password_hash`).
- **Error Responses:**
  - `401 Unauthorized`: Missing, malformed, invalid, or expired Bearer token.

---

## 5. Update Current User Profile & Settings
- **Method & Endpoint:** `PATCH /api/v1/users/me`
- **Auth:** `Authorization: Bearer <jwt>`
- **Request Body (all fields optional):**
  ```json
  {
    "full_name": "Sithavan K",
    "currency": "INR",
    "monthly_budget_alert_pct": 75
  }
  ```
- **Validation Conditions:**
  - `full_name`: 2–100 chars when provided.
  - `currency`: one of `USD`, `INR`, `EUR`, `GBP`.
  - `monthly_budget_alert_pct`: integer between `10` and `100`.
- **Response (`200 OK`):** Updated `UserResponse`.
- **Error Responses:**
  - `401 Unauthorized`: Invalid or missing token.
  - `422 Unprocessable Entity`: Invalid currency, threshold out of `10..100`, or invalid name.

---

## 6. Categories Endpoints
- `GET /api/v1/categories?type=expense|income` (`200 OK`, Auth required) — Lists categories owned by the authenticated user.
- `POST /api/v1/categories` (`201 Created`, Auth required) — Body: `{ name, type, color, icon }`. Errors: `409` duplicate name+type, `422` invalid hex color or name.
- `DELETE /api/v1/categories/{category_id}` (`200 OK`, Auth required) — Errors: `404` missing/not owned, `409` category still has expenses or income.

## 7. Expenses Endpoints
- `GET /api/v1/expenses?search=&category_id=&page=1&page_size=8` (`200 OK`, Auth required) — Returns `{ items, total, page, page_size, total_pages }`.
- `POST /api/v1/expenses` (`201 Created`, Auth required) — Body: `{ category_id, amount (>0, <=999999999.99), expense_date (<=today, >=2000-01-01), description (<=255) }`. Evaluates monthly budget alerts automatically. Errors: `400` wrong category type, `404` invalid/unowned category, `422` validation failure.
- `PUT /api/v1/expenses/{expense_id}` (`200 OK`, Auth required) — Updates user-owned expense and re-evaluates budget alerts. Errors: `404` not found/not owned.
- `DELETE /api/v1/expenses/{expense_id}` (`200 OK`, Auth required) — Deletes user-owned expense.

## 8. Income Endpoints
- `GET /api/v1/income?search=&category_id=&page=1&page_size=8` (`200 OK`, Auth required) — Searches across `source`, `description`, and `category.name`.
- `POST /api/v1/income` (`201 Created`, Auth required) — Body: `{ category_id, amount, source (1..100), description, income_date }`.
- `PUT /api/v1/income/{income_id}` (`200 OK`, Auth required) — Updates user-owned income record.
- `DELETE /api/v1/income/{income_id}` (`200 OK`, Auth required) — Deletes user-owned income record.

---

## 9. Budgets Endpoints
- `GET /api/v1/budgets?month=YYYY-MM` (`200 OK`, Auth required) — Lists budgets for the month with computed `spent`, `remaining`, `percentage`, and `is_exceeded`.
- `POST /api/v1/budgets` (`200 OK`, Auth required) — Upserts overall (`category_id: null`) or expense-category monthly budget (`amount > 0`) and evaluates budget threshold notifications. Errors: `400` income category used, `404` unowned category, `422` invalid month/amount.
- `DELETE /api/v1/budgets/{budget_id}` (`200 OK`, Auth required) — Deletes user-owned budget.

## 10. Notifications Endpoints
- `GET /api/v1/notifications` (`200 OK`, Auth required) — Lists latest 20 budget warning/exceeded notifications.
- `PATCH /api/v1/notifications/{notification_id}/read` (`200 OK`, Auth required) — Marks user-owned notification as read.

## 11. Dashboard & Reports Endpoints
- `GET /api/v1/reports/dashboard` (`200 OK`, Auth required) — Returns `total_income`, `total_expenses`, `balance`, `transaction_count`, `unread_notifications`, `monthly_series`, `category_breakdown`, and `recent_transactions`.
- `GET /api/v1/reports/transactions?start_date=&end_date=&category_id=` (`200 OK`, Auth required) — Returns `total_income`, `total_expenses`, `net_savings`, and filtered `items`. Errors: `422` when `start_date > end_date`.

---

## 12. AI Financial Insights Endpoints
- `GET /api/v1/ai/insights` (`200 OK`, Auth required) — Returns `{ source, summary, patterns, suggestions, answer }`. Sends only anonymized aggregates to Gemini API when `AI_API_KEY` is configured; falls back cleanly to deterministic insights otherwise.
- `POST /api/v1/ai/ask` (`200 OK`, Auth required) — Body: `{ "question": "..." }` (`3..300` chars). Answers natural-language financial questions strictly in read-only mode. Errors: `401` missing/invalid JWT, `422` invalid question length.
