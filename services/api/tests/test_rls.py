"""Row-Level Security checked directly in PostgreSQL, bypassing the API code."""
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import errors

from app.config import DATABASE_URL
from app.main import app

client = TestClient(app)
LAW = {"X-Tenant-Id": "demo-law-firm"}
CONTRACT = b"1. Services. Contractor develops the application.\n"


def app_conn(tenant: str | None = None):
    """A connection as the API's role. With a tenant, RLS sees that tenant only."""
    conn = psycopg.connect(DATABASE_URL)
    if tenant is not None:
        conn.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant,))
    return conn


def upload_for_law_firm():
    r = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")})
    assert r.status_code == 200


def test_api_role_cannot_bypass_rls():
    with app_conn() as conn:
        (bypass,) = conn.execute("SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user").fetchone()
    assert bypass is False


def test_no_rows_are_visible_without_tenant_context():
    upload_for_law_firm()
    with app_conn() as conn:
        assert conn.execute("SELECT count(*) FROM documents").fetchone()[0] == 0


def test_other_tenant_rows_stay_hidden_even_with_explicit_filter():
    upload_for_law_firm()
    with app_conn("demo-dental-clinic") as conn:
        assert conn.execute("SELECT count(*) FROM documents WHERE tenant_id = 'demo-law-firm'").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM document_versions").fetchone()[0] == 0


def test_cannot_insert_a_row_for_another_tenant():
    with app_conn("demo-dental-clinic") as conn:
        with pytest.raises(errors.InsufficientPrivilege):  # RLS WITH CHECK
            conn.execute("INSERT INTO documents (id, tenant_id, title) VALUES ('doc_x', 'demo-law-firm', 'x')")
            conn.commit()


def test_audit_log_is_append_only_for_the_api_role():
    upload_for_law_firm()
    with app_conn("demo-law-firm") as conn:
        with pytest.raises(errors.InsufficientPrivilege):
            conn.execute("DELETE FROM audit_log")
            conn.commit()
