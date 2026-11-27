"""
Shared test setup for the opsboard backend.

The tests run against a real PostgreSQL database, the same engine the app
uses in production. Connection details come from the usual POSTGRES_*
environment variables (defaults match the README's local setup).

Each pytest-xdist worker gets its own database (opsboard_test_gw0,
opsboard_test_gw1, ...) so parallel runs never share tables.
"""
import os

import psycopg2
import pytest
from psycopg2 import sql

WORKER = os.environ.get("PYTEST_XDIST_WORKER", "main")
TEST_DB = f"opsboard_test_{WORKER}"

os.environ.setdefault("POSTGRES_USER", "opsboard")
os.environ.setdefault("POSTGRES_PASSWORD", "opsboard")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5432")
os.environ["POSTGRES_DB"] = TEST_DB
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")


def _create_test_database():
    conn = psycopg2.connect(
        dbname="postgres",
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
    )
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(TEST_DB)))
        cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DB)))
    conn.close()


# The app creates its tables when it is imported, so the database must
# exist before the import below.
_create_test_database()

from fastapi.testclient import TestClient  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "Sup3r-secret!"


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty every table after each test so tests never depend on each other."""
    yield
    with engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE bookings, sales_records, users RESTART IDENTITY CASCADE")


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def register(client, email="ada@example.com", password=PASSWORD, full_name="Ada Lovelace"):
    return client.post("/auth/register", json={"email": email, "password": password, "full_name": full_name})


def login(client, email="ada@example.com", password=PASSWORD):
    return client.post("/auth/login", data={"username": email, "password": password})


def auth_headers(client, email="ada@example.com"):
    register(client, email=email)
    token = login(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def headers(client):
    return auth_headers(client)


@pytest.fixture
def other_headers(client):
    return auth_headers(client, email="grace@example.com")
