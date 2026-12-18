# Expense Tracker — QA Test Plan & Execution Matrix

All automated tests are executed via:
- **Backend (`37` pytest tests):** `backend\.venv\Scripts\python.exe -m pytest -v`
- **Frontend (`10` Vitest tests):** `cd frontend && npm test`

---

## 1. Frontend Unit, Integration & Security Tests (`Vitest` + `Testing Library`)

| Test Case ID | Test Scenario | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Pass/Fail |
|---|---|---|---|---|---|---|---|
| `TC-FE-01` | Email format validation | None | Call `validateEmail()` with valid, empty, and malformed strings | `sithavan@example.com`, `""`, `bad-email` | Returns `""` for valid; error message for invalid/empty | Matched expected messages | **Pass** |
| `TC-FE-02` | Password security policy | None | Call `validatePassword()` with strong and weak variants | `Strong@123`, `weak`, `alllower1!`, `NoNumber!!`, `NoSymbol123` | Strong returns `""`; weak variants return specific policy errors | Matched all policy assertions | **Pass** |
| `TC-FE-03` | Amount boundaries & decimals | None | Call `validateAmount()` on valid, `0`, negative, max, over-max, 3 decimals | `25.50`, `0`, `-10`, `999999999.99`, `1000000000`, `10.999` | Rejects `<=0`, `>MAX_AMOUNT`, and `>2` decimals | Matched all boundary rules | **Pass** |
| `TC-FE-04` | Calendar & future date check | None | Call `validateDate()` on valid, Feb 30, pre-2000, and future dates | `2026-02-28`, `2026-02-30`, `1995-01-01`, `2099-01-01` | Valid passes; invalid calendar/range rejected | Matched expected errors | **Pass** |
| `TC-FE-05` | Description, category & month bounds | None | Validate `255` vs `256` chars, `1`-char category, month `2026-13` | `'a'*255`, `'a'*256`, `'A'`, `'2026-13'` | Boundary max passes; overflow and invalid month fail | Matched expected errors | **Pass** |
| `TC-FE-06` | Landing page rendering | App mounted at `/` | Render `AppRoutes` at `/` | Route `/` | Brand `Expense Tracker` and `Get Started` CTA visible | Rendered cleanly | **Pass** |
| `TC-FE-07` | Protected route auth guard | Unauthenticated session | Navigate to `/dashboard` without JWT | Route `/dashboard` | Redirects to `/login` (`Welcome Back`) | Redirected to LoginPage | **Pass** |
| `TC-FE-08` | User registration & empty state | Clean storage | Fill Register form and submit | `sithavan@test.com` / `Secret@123` | Navigates to Dashboard showing `No transactions yet` | Dashboard rendered empty state | **Pass** |
| `TC-FE-09` | Wrong login password & duplicate email | Registered user `dup@test.com` | Sign out, attempt wrong password login, then re-register `dup@test.com` | `Wrong@123`, duplicate `dup@test.com` | Login fails (`Invalid email or password`); duplicate rejected | Both errors displayed | **Pass** |
| `TC-FE-10` | Expense negative validation & save | Logged-in user | Open Add Expense, submit `-50`, fix to `45.50` + `Team Lunch`, submit | `-50` then `45.50`, `Team Lunch` | `-50` blocked; `45.50` saved and rendered in table | Blocked `-50`, saved `Team Lunch` | **Pass** |

---

## 2. Backend Auth, Users, DB & Migration Tests (`pytest`)

| Test Case ID | Test Scenario | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Pass/Fail |
|---|---|---|---|---|---|---|---|
| `TC-BE-01` | Valid user registration | Fresh test DB | `POST /api/v1/auth/register` | `sithavan@example.com`, `Password@123` | `201`, JWT issued, 6 starter categories seeded, no `password_hash` | `201`, 6 categories, safe user JSON | **Pass** |
| `TC-BE-02` | Valid user login | User registered | `POST /api/v1/auth/login` with uppercase email | `SITHAVAN@example.com`, `Password@123` | `200`, valid bearer JWT returned | `200` + JWT returned | **Pass** |
| `TC-BE-03` | Get & update current user | Authenticated JWT | `GET` then `PATCH /api/v1/users/me` | `currency: INR`, `alert_pct: 75` | `200`, updated fields persisted | `200`, `INR` & `75` persisted | **Pass** |
| `TC-BE-04` | Invalid email rejection | None | `POST /api/v1/auth/register` | `not-an-email` | `422 Unprocessable Entity` | Returned `422` | **Pass** |
| `TC-BE-05` | Duplicate email rejection | `dup@example.com` exists | `POST /api/v1/auth/register` with `DUP@example.com` | `DUP@example.com` | `409 Conflict` | Returned `409` | **Pass** |
| `TC-BE-06` | Weak password policy (5 cases) | None | `POST /api/v1/auth/register` with 5 weak passwords | `short1!`, `alllowercase1!`, `ALLUPPERCASE1!`, `NoDigitsHere!`, `NoSymbol123` | All 5 rejected with `422` | All 5 returned `422` | **Pass** |
| `TC-BE-07` | Incorrect login password | User registered | `POST /api/v1/auth/login` | `WrongPassword@1` | `401 Unauthorized` | Returned `401` | **Pass** |
| `TC-BE-08` | Unsupported currency rejected | Authenticated JWT | `PATCH /api/v1/users/me` | `currency: XYZ` | `422 Unprocessable Entity` | Returned `422` | **Pass** |
| `TC-BE-09` | Alert threshold boundaries | Authenticated JWT | `PATCH /api/v1/users/me` with `10`, `100`, `9`, `101` | `10`, `100`, `9`, `101` | `10` & `100` -> `200`; `9` & `101` -> `422` | Exact match | **Pass** |
| `TC-BE-10` | DB `CHECK (amount > 0)` constraint | Registered user + category | Insert `Expense(amount=0.00)` directly via ORM | `amount=0.00` | `IntegrityError` raised by SQL engine | Raised `IntegrityError` | **Pass** |
| `TC-BE-11` | Missing JWT on protected route | None | `GET /api/v1/users/me` without header | No Authorization header | `401 Unauthorized` | Returned `401` | **Pass** |
| `TC-BE-12` | Bad/expired JWT & user isolation | Two users A & B | Call `/users/me` with malformed JWT, expired JWT, and User B JWT | `bad.jwt.token`, `-5m` exp, User B token | Bad/expired -> `401`; User B receives only B's data | Passed all checks | **Pass** |
| `TC-BE-13` | Alembic initial migration | Empty DB file | Run `alembic upgrade head` | Migration `0001_initial_schema` | All 6 tables created (`users`, `categories`, `expenses`, `income`, `budgets`, `notifications`) | All 6 tables verified | **Pass** |
| `TC-BE-14` | Production rejects dev JWT secret | None | Instantiate `Settings(APP_ENV='production')` | Default `JWT_SECRET_KEY` | Raises `ValueError` | Raised `ValueError` | **Pass** |

---

## 3. Categories, Expenses, Income, Budgets & Reports Tests (`pytest`)

| Test Case ID | Test Scenario | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Pass/Fail |
|---|---|---|---|---|---|---|---|
| `TC-BE-15` | List, create & filter categories | Authenticated user | `GET`, `POST`, `GET ?type=expense` on `/categories` | `Subscriptions` (`#8b5cf6`) | `201` created; filtered list returns expense only | Passed | **Pass** |
| `TC-BE-16` | Duplicate category & bad hex color | Seeded categories | `POST /categories` with `food & dining` & `color: red` | `food & dining`, `red` | Duplicate -> `409`; bad hex -> `422` | Returned `409` and `422` | **Pass** |
| `TC-BE-17` | Delete category in use blocked | Expense linked to category | Delete unused category (`200`), then delete used category | Unused vs used `category_id` | Unused -> `200`; used -> `409 Conflict` | Returned `200` then `409` | **Pass** |
| `TC-BE-18` | Expense CRUD & float JSON output | Authenticated user | `POST`, `PUT`, `GET ?search=`, `DELETE` on `/expenses` | `42.75` -> `55.25`, `Weekly Groceries` | `201`/`200`, `amount` is JSON `float`, deleted cleanly | Passed | **Pass** |
| `TC-BE-19` | Income CRUD & source search | Authenticated user | `POST`, `GET ?search=Payroll`, `PUT`, `DELETE` on `/income` | `3200.00`, `Acme Corp Payroll` | `201`/`200`, source filter matches, deleted cleanly | Passed | **Pass** |
| `TC-BE-20` | Negative transaction checks | Authenticated user | Submit `-10`, `0`, tomorrow's date, and income category for expense | `-10`, `0`, `today+1`, `inc_cat` | Amounts/date -> `422`; wrong type -> `400` | Returned `422` and `400` | **Pass** |
| `TC-BE-21` | Boundaries, pagination & empty search | Authenticated user | Test `999999999.99` vs `1B`, desc `255` vs `256`, 5 rows page 2 | Boundary inputs + 5 expenses | `999999999.99`/`255` pass; over-max fail; 3 pages | Passed | **Pass** |
| `TC-BE-22` | Security: IDOR, SQLi & missing auth | Two users A & B | User B accesses/edits/deletes A's records; SQLi `' OR '1'='1` in search | Cross-user IDs, `' OR '1'='1` | Cross-user -> `404`; SQLi -> `200` with 0 rows; no auth -> `401` | Passed | **Pass** |
| `TC-BE-23` | Budget upsert, usage % & delete | Authenticated user | Upsert budget `200`->`300`, log `150` expense, check usage, delete | `300.00`, `150.00` | Single row, `spent=150`, `remaining=150`, `50%` | Passed | **Pass** |
| `TC-BE-24` | Budget exceeded & notification read | Budget `100.00` | Log `125.00` expense, check `/notifications`, `PATCH /read` | `125.00` vs `100.00` | `is_exceeded=True`, `danger` alert created, marked read | Passed | **Pass** |
| `TC-BE-25` | Negative budget & report date checks | Authenticated user | Budget `0`, month `2026-13`, income category budget, `start > end` | `0`, `2026-13`, `inc_cat`, `today > yesterday` | `422` / `400` | Passed | **Pass** |
| `TC-BE-26` | Dashboard & filtered report totals | New user -> add 3 rows | Check empty dashboard (`0.0`), add income/expenses, filter today | `2000` income, `450.5` + `100` expenses | `balance=1449.5`; filtered report excludes older row | Passed | **Pass** |
| `TC-BE-27` | Budget & report user isolation | Users A & B | A exceeds budget; check B's budget spent, A's budget/notif IDs | Cross-user IDs | B's `spent=0.0`; cross-user delete/read -> `404`; unauth -> `401` | Passed | **Pass** |

---

## 4. AI Evaluation Tests (`pytest`)

| Test Case ID | Test Scenario | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Pass/Fail |
|---|---|---|---|---|---|---|---|
| `TC-AI-01` | Empty data skips external AI call | User with 0 transactions | Call `GET /api/v1/ai/insights` with monkeypatched `httpx.Client.post` | 0 transactions | Returns `rule-based-fallback`; 0 external calls | Passed (`called=False`) | **Pass** |
| `TC-AI-02` | Valid AI JSON + zero PII leakage | User with transactions | Mock Gemini response, call `GET /ai/insights`, inspect payload | Mocked valid JSON | `source='gemini-api'`; email/name/id/descriptions absent | Passed | **Pass** |
| `TC-AI-03` | Malformed AI output rejected | `AI_API_KEY` set | Mock invalid schema JSON (`summary: "ok"`), call `GET /ai/insights` | `{"summary":"ok"}` | Validation catches error & returns `rule-based-fallback` | Passed | **Pass** |
| `TC-AI-04` | AI API timeout & key protection | `AI_API_KEY` set | Raise `httpx.ReadTimeout`, call `GET /ai/insights` | `SUPER-SECRET-DO-NOT-LEAK` | `200 OK` fallback; secret never exposed in response | Passed | **Pass** |
| `TC-AI-05` | Natural language `/ai/ask` & auth | User with transactions | Test unauth (`401`), `<3` chars (`422`), valid question (`200`) | `"What is my top spending category?"` | Returns answer referencing `Food & Dining` | Passed | **Pass** |
| `TC-AI-06` | Read-only AI invariant | User with transactions | Count DB rows before and after `/ai/insights` and `/ai/ask` | `expenses`, `income`, `budgets`, `categories` | Counts identical before & after | Passed (`before == after`) | **Pass** |
