"""Data access. Every function runs inside tenant_db(tenant): RLS in PostgreSQL limits rows
to that tenant, even if a query forgets a WHERE clause."""
from datetime import datetime

from psycopg.types.json import Jsonb

from app.db import tenant_db


def _j(value):
    return Jsonb(value) if value is not None else None


def _plain(row: dict) -> dict:
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in row.items()}


def _version(row: dict) -> dict:
    return {"version": row["version"], "text": row["text"], "clauses": row["clauses"],
            "note": row["note"], "created_at": row["created_at"].isoformat()}


def _insert_version(conn, tenant: str, doc_id: str, version: dict) -> None:
    conn.execute(
        "INSERT INTO document_versions (document_id, tenant_id, version, text, clauses, note) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (doc_id, tenant, version["version"], version["text"], _j(version["clauses"]), version["note"]),
    )


def _with_versions(conn, rows: list[dict]) -> list[dict]:
    docs = []
    for row in rows:
        versions = conn.execute(
            "SELECT version, text, clauses, note, created_at FROM document_versions "
            "WHERE document_id = %s ORDER BY version",
            (row["id"],),
        ).fetchall()
        docs.append({"id": row["id"], "tenant": row["tenant"], "title": row["title"],
                     "versions": [_version(v) for v in versions]})
    return docs


# Documents

def create_document(tenant: str, doc_id: str, title: str, version: dict) -> None:
    with tenant_db(tenant) as conn:
        conn.execute("INSERT INTO documents (id, tenant_id, title) VALUES (%s, %s, %s)",
                     (doc_id, tenant, title))
        _insert_version(conn, tenant, doc_id, version)


def add_version(tenant: str, doc_id: str, version: dict) -> None:
    with tenant_db(tenant) as conn:
        _insert_version(conn, tenant, doc_id, version)


def list_documents(tenant: str) -> list[dict]:
    with tenant_db(tenant) as conn:
        rows = conn.execute("SELECT id, tenant_id AS tenant, title FROM documents "
                            "ORDER BY created_at, id").fetchall()
        return _with_versions(conn, rows)


def get_document(tenant: str, doc_id: str) -> dict | None:
    with tenant_db(tenant) as conn:
        rows = conn.execute("SELECT id, tenant_id AS tenant, title FROM documents WHERE id = %s",
                            (doc_id,)).fetchall()
        docs = _with_versions(conn, rows)
        return docs[0] if docs else None


# Client requests

def create_request(tenant: str, record: dict) -> dict:
    with tenant_db(tenant) as conn:
        row = conn.execute(
            "INSERT INTO client_requests (id, tenant_id, client_name, contact, request_type, description, "
            "status, consent) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "RETURNING id, tenant_id AS tenant, client_name, contact, request_type, description, status, "
            "consent, created_at",
            (record["id"], tenant, record["client_name"], record["contact"], record["request_type"],
             record["description"], record["status"], _j(record["consent"])),
        ).fetchone()
        return _plain(row)


def list_requests(tenant: str) -> list[dict]:
    with tenant_db(tenant) as conn:
        rows = conn.execute(
            "SELECT id, tenant_id AS tenant, client_name, contact, request_type, description, status, "
            "consent, created_at FROM client_requests ORDER BY created_at, id").fetchall()
        return [_plain(r) for r in rows]


# Reviews

_REVIEW_COLUMNS = ("id, tenant_id AS tenant, task, document_ids, route, models, plan, findings, "
                   "rejected, status, decision, created_at")


def create_review(tenant: str, record: dict) -> None:
    with tenant_db(tenant) as conn:
        conn.execute(
            "INSERT INTO reviews (id, tenant_id, task, document_ids, route, models, plan, findings, "
            "rejected, status, decision) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (record["id"], tenant, record["task"], _j(record["document_ids"]), record["route"],
             _j(record["models"]), _j(record["plan"]), _j(record["findings"]), _j(record["rejected"]),
             record["status"], _j(record["decision"])),
        )


def get_review(tenant: str, review_id: str) -> dict | None:
    with tenant_db(tenant) as conn:
        row = conn.execute(f"SELECT {_REVIEW_COLUMNS} FROM reviews WHERE id = %s", (review_id,)).fetchone()
        return _plain(row) if row else None


def list_reviews(tenant: str) -> list[dict]:
    with tenant_db(tenant) as conn:
        rows = conn.execute(f"SELECT {_REVIEW_COLUMNS} FROM reviews ORDER BY created_at, id").fetchall()
        return [_plain(r) for r in rows]


def update_review(tenant: str, review_id: str, status: str, decision: dict) -> None:
    with tenant_db(tenant) as conn:
        conn.execute("UPDATE reviews SET status = %s, decision = %s WHERE id = %s",
                     (status, _j(decision), review_id))


# Audit log (append-only)

def audit(tenant: str, actor: str, action: str, route: str | None = None, details: dict | None = None) -> None:
    with tenant_db(tenant) as conn:
        conn.execute(
            "INSERT INTO audit_log (tenant_id, actor, action, route, details) VALUES (%s, %s, %s, %s, %s)",
            (tenant, actor, action, route, Jsonb(details or {})),
        )


def list_audit(tenant: str) -> list[dict]:
    with tenant_db(tenant) as conn:
        rows = conn.execute("SELECT id, tenant_id AS tenant, actor, action, route, details, at "
                            "FROM audit_log ORDER BY at, id").fetchall()
        return [_plain(r) for r in rows]
