"""Tests run against a real PostgreSQL (docker compose up -d). Each test starts with empty tables.
TRUNCATE needs the owner role, so the tests use TEST_ADMIN_URL; the API uses DATABASE_URL."""
import os

import psycopg
import pytest

ADMIN_URL = os.getenv("TEST_ADMIN_URL", "postgresql://lexflow:lexflow_dev@localhost:5432/lexflow")
TABLES = "documents, document_versions, client_requests, reviews, audit_log, checkpoints, checkpoint_blobs, checkpoint_writes"


@pytest.fixture(autouse=True)
def empty_database():
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
    yield
