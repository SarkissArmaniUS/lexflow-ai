-- LexFlow schema with Row-Level Security (RLS).
-- Runs once, when the Postgres volume is created (mounted into docker-entrypoint-initdb.d).
-- Run `docker compose down -v` to recreate the database from scratch.

CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector: for embeddings in a later step

-- The API connects as this role. It is not the table owner, not a superuser and has no
-- BYPASSRLS, so the policies below always apply. Dev password only.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lexflow_app') THEN
    CREATE ROLE lexflow_app LOGIN PASSWORD 'lexflow_app_dev' NOSUPERUSER NOBYPASSRLS;
  END IF;
END
$$;

-- Tenant policy. Must match TENANTS in services/api/app/store.py.
CREATE TABLE tenants (
  id     text PRIMARY KEY,
  name   text NOT NULL,
  policy text NOT NULL CHECK (policy IN ('cloud_allowed', 'local_only'))
);
INSERT INTO tenants (id, name, policy) VALUES
  ('demo-law-firm', 'Demo Law Firm', 'cloud_allowed'),
  ('demo-dental-clinic', 'Demo Dental Clinic', 'local_only');

CREATE TABLE documents (
  id         text PRIMARY KEY,
  tenant_id  text NOT NULL REFERENCES tenants (id),
  title      text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE document_versions (
  id          bigserial PRIMARY KEY,
  document_id text NOT NULL REFERENCES documents (id),
  tenant_id   text NOT NULL REFERENCES tenants (id),
  version     integer NOT NULL,
  text        text NOT NULL,
  clauses     jsonb NOT NULL,
  note        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now(),
  UNIQUE (document_id, version)
);

CREATE TABLE client_requests (
  id           text PRIMARY KEY,
  tenant_id    text NOT NULL REFERENCES tenants (id),
  client_name  text NOT NULL,
  contact      text NOT NULL,
  request_type text NOT NULL,
  description  text NOT NULL,
  status       text NOT NULL DEFAULT 'new',
  consent      jsonb NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE reviews (
  id           text PRIMARY KEY,
  tenant_id    text NOT NULL REFERENCES tenants (id),
  task         text NOT NULL,
  document_ids jsonb NOT NULL,
  route        text NOT NULL,
  models       jsonb NOT NULL,
  plan         jsonb NOT NULL,
  findings     jsonb NOT NULL,
  rejected     jsonb NOT NULL,
  status       text NOT NULL,
  decision     jsonb,
  created_at   timestamptz NOT NULL DEFAULT now()
);

-- Append-only: the app role may read and insert, never update or delete.
CREATE TABLE audit_log (
  id        bigserial PRIMARY KEY,
  tenant_id text NOT NULL REFERENCES tenants (id),
  actor     text NOT NULL,
  action    text NOT NULL,
  route     text,
  details   jsonb NOT NULL DEFAULT '{}'::jsonb,
  at        timestamptz NOT NULL DEFAULT now()
);

-- RLS: a row is visible only when its tenant_id equals the tenant set for this transaction
-- with set_config('app.tenant_id', ..., true). If the setting is missing, no rows match.
ALTER TABLE documents          ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_versions  ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_requests    ENABLE ROW LEVEL SECURITY;
ALTER TABLE reviews            ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log          ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents          FORCE ROW LEVEL SECURITY;
ALTER TABLE document_versions  FORCE ROW LEVEL SECURITY;
ALTER TABLE client_requests    FORCE ROW LEVEL SECURITY;
ALTER TABLE reviews            FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_log          FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON documents
  USING (tenant_id = current_setting('app.tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON document_versions
  USING (tenant_id = current_setting('app.tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON client_requests
  USING (tenant_id = current_setting('app.tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON reviews
  USING (tenant_id = current_setting('app.tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON audit_log
  USING (tenant_id = current_setting('app.tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

-- Privileges for the app role. No DELETE anywhere; no UPDATE on audit_log.
GRANT USAGE ON SCHEMA public TO lexflow_app;
GRANT SELECT ON tenants TO lexflow_app;
GRANT SELECT, INSERT, UPDATE ON documents, document_versions, client_requests, reviews TO lexflow_app;
GRANT SELECT, INSERT ON audit_log TO lexflow_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO lexflow_app;
