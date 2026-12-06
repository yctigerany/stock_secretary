from contextlib import contextmanager

import psycopg
from pgvector.psycopg import register_vector

from app.config import DATABASE_URL


@contextmanager
def get_conn():
    """離開with區塊時自動commit；發生例外則 rollback"""
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        yield conn