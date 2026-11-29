import os

os.environ["NEXUS_JWT_SECRET"] = "test-secret-key-for-nexus-sprint-one-32b"
os.environ["NEXUS_SEED_DEMO_USERS"] = "0"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from nexus.database import Base, get_db
from nexus.main import create_app
from nexus.models import User
from nexus.security import hash_password


DEFAULT_PASSWORD = "parola-test-123"


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def client(db_session):
    app = create_app(initialize_db=False)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def make_user(db, username: str, role: str, password: str = DEFAULT_PASSWORD) -> User:
    user = User(
        username=username,
        password_hash=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    return user


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(client, username: str, password: str = DEFAULT_PASSWORD) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def upload_document(client, token: str, filename: str, content: bytes, classification: str):
    return client.post(
        "/api/v1/documents",
        headers=auth_header(token),
        files={"file": (filename, content)},
        data={"classification": classification},
    )
