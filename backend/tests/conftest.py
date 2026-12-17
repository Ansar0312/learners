"""Tests run against a SEPARATE PostgreSQL database (TEST_DATABASE_URL).

All tables in that database are dropped and recreated at the start of the run
and emptied before every test, so never point it at your real database.
"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app  # also registers all models on Base.metadata

if not settings.test_database_url:
    pytest.exit("Set TEST_DATABASE_URL in backend/.env to run the tests.", returncode=1)
if settings.test_database_url == settings.database_url:
    pytest.exit("TEST_DATABASE_URL must be different from DATABASE_URL.", returncode=1)

engine = create_engine(settings.test_database_url)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_tables():
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE favorites, waitlist, notifications, messages, reviews, bookings, tutoring_sessions, users RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    def _get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register(client, username: str, password: str = "secret123") -> dict:
    r = client.post("/api/auth/register", json={"username": username, "password": password})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def future_iso(days: int = 2) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


_slot = iter(range(10_000))


def make_session(client, headers: dict, **overrides) -> dict:
    # each call gets its own 2-hour slot, so test sessions never overlap by accident
    start = datetime.now(timezone.utc) + timedelta(days=2, hours=2 * next(_slot))
    body = {"title": "Limits and derivatives", "subject": "Calculus", "starts_at": start.isoformat(), "place": "Library, room 2"}
    body.update(overrides)
    r = client.post("/api/sessions", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def tutor(client):
    return register(client, "tutor_aigerim")


@pytest.fixture
def student(client):
    return register(client, "student_dias")


@pytest.fixture
def other(client):
    return register(client, "other_madina")
