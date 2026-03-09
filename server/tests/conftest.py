from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.__main__ import app

TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture
def client():
    """
    Spin up a fully isolated in-memory database per test.

    We patch the engine and SessionLocal used by the app's lifespan so that
    seed data lands in the test database (not the shared global one), and
    override get_db so every request also uses the same test database.
    """
    test_engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        session = TestSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    with (
        patch("app.__main__.engine", test_engine),
        patch("app.__main__.SessionLocal", TestSessionLocal),
        TestClient(app, raise_server_exceptions=True) as c,
    ):
        yield c

    app.dependency_overrides.clear()
