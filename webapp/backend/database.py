"""
Database connection management.
Uses psycopg2 connection pooling for efficient PostgreSQL access.
Reads from the existing job_intelligent_dw database without modifying the star schema.
"""

import psycopg2
import psycopg2.pool
import psycopg2.extras
from contextlib import contextmanager
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS
import os

# Connection pool (min 2, max 10 connections)
_pool = None


def get_pool():
    """Lazy-initialize the connection pool."""
    global _pool
    if _pool is None:
        _pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=2,
            maxconn=10,
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
        )
    return _pool


@contextmanager
def get_connection():
    """Context manager for database connections from the pool."""
    pool = get_pool()
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


@contextmanager
def get_cursor(dict_cursor=False):
    """Context manager that yields a cursor (optionally a RealDictCursor)."""
    with get_connection() as conn:
        cursor_factory = psycopg2.extras.RealDictCursor if dict_cursor else None
        cursor = conn.cursor(cursor_factory=cursor_factory)
        try:
            yield cursor
        finally:
            cursor.close()


def init_webapp_schema():
    """Execute the webapp DDL script to create user tables if they don't exist."""
    schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "schema_webapp.sql")

    if not os.path.exists(schema_path):
        print(f"⚠️  Web app schema file not found at {schema_path}")
        return False

    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            with open(schema_path, "r", encoding="utf-8") as f:
                sql = f.read()
            cursor.execute(sql)
            conn.commit()
            print("✅ Web app schema initialized successfully.")
            return True
        except Exception as e:
            print(f"❌ Error initializing web app schema: {e}")
            conn.rollback()
            return False
        finally:
            cursor.close()


def close_pool():
    """Close all connections in the pool."""
    global _pool
    if _pool:
        _pool.closeall()
        _pool = None
