"""PostgreSQL connection. The API connects as the lexflow_app role, which is subject to RLS."""
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import DATABASE_URL


@contextmanager
def tenant_db(tenant: str):
    """One transaction with the tenant set for RLS. set_config(..., true) lasts only until commit."""
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SELECT set_config('app.tenant_id', %s, true)", (tenant,))
            yield conn
