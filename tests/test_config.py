import pytest
from fastapi.testclient import TestClient

import nexus.config as app_config
import nexus.database as database_module
from nexus.main import create_app
from nexus.models import User


def test_non_demo_mode_requires_jwt_secret(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", False)
    monkeypatch.setattr(app_config, "JWT_SECRET", "")
    with pytest.raises(RuntimeError, match="NEXUS_JWT_SECRET"):
        create_app()


def test_non_demo_mode_rejects_short_jwt_secret(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", False)
    monkeypatch.setattr(app_config, "JWT_SECRET", "kisa-anahtar")
    with pytest.raises(RuntimeError, match="en az 32 karakter"):
        create_app()


def test_non_demo_mode_accepts_long_secret(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", False)
    monkeypatch.setattr(app_config, "JWT_SECRET", "a" * 32)
    assert create_app(initialize_db=False) is not None


def test_demo_mode_allows_default_secret(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", True)
    monkeypatch.setattr(app_config, "JWT_SECRET", "dev-only-secret-change-me")
    assert create_app(initialize_db=False) is not None


def test_demo_users_seeded_only_when_explicitly_enabled(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", True)
    monkeypatch.setattr(database_module, "init_db", lambda: None)
    monkeypatch.setattr(database_module, "SessionLocal", lambda: db_session)
    with TestClient(create_app(initialize_db=True)):
        pass
    roles = {user.role for user in db_session.query(User).all()}
    assert roles == {"admin", "analyst", "viewer"}
    assert db_session.query(User).count() == 3


def test_demo_users_not_seeded_by_default(db_session, monkeypatch):
    monkeypatch.setattr(app_config, "SEED_DEMO_USERS", False)
    monkeypatch.setattr(database_module, "init_db", lambda: None)
    monkeypatch.setattr(database_module, "SessionLocal", lambda: db_session)
    with TestClient(create_app(initialize_db=True)):
        pass
    assert db_session.query(User).count() == 0
