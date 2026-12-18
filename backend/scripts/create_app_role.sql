-- Least-Privilege PostgreSQL Runtime Role Setup
-- Run as PostgreSQL admin/migration owner during production provisioning.
-- Replace 'CHANGE_STRONG_APP_PASSWORD' before executing in production.

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'expense_tracker_app') THEN
    CREATE ROLE expense_tracker_app LOGIN PASSWORD 'CHANGE_STRONG_APP_PASSWORD'
      NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
  END IF;
END
$$;

GRANT CONNECT ON DATABASE expense_tracker TO expense_tracker_app;
GRANT USAGE ON SCHEMA public TO expense_tracker_app;

-- Grant DML only (no DDL / DROP / ALTER) on application tables
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  users,
  categories,
  expenses,
  income,
  budgets,
  notifications,
  password_reset_tokens
TO expense_tracker_app;

-- Grant sequence usage if future tables use serial/identity columns
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO expense_tracker_app;

-- Allow future tables/sequences created by migrations to inherit DML permissions
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO expense_tracker_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO expense_tracker_app;
