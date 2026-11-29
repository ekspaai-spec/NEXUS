from datetime import timedelta

from nexus.security import create_access_token

from tests.conftest import DEFAULT_PASSWORD, auth_header, login, make_user


def test_login_success(client, db_session):
    make_user(db_session, "admin-test", "admin")
    token = login(client, "admin-test")
    assert len(token) > 20


def test_login_wrong_password(client, db_session):
    make_user(db_session, "analyst-test", "analyst")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "analyst-test", "password": "yanlis-parola"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_login_unknown_user(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "yok-boyle-kullanici", "password": "parola"},
    )
    assert response.status_code == 401


def test_login_case_insensitive_username(client, db_session):
    make_user(db_session, "admin-test", "admin")
    token = login(client, "Admin-Test")
    assert len(token) > 20


def test_lockout_after_five_failed_attempts(client, db_session):
    make_user(db_session, "analyst-test", "analyst")
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "analyst-test", "password": "yanlis-parola"},
        )
        assert response.status_code == 401
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "analyst-test", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 423
    assert response.json()["error"]["code"] == "account_locked"


def test_auth_me_returns_role(client, db_session):
    make_user(db_session, "analyst-test", "analyst")
    token = login(client, "analyst-test")
    response = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["role"] == "analyst"


def test_expired_token_rejected(client, db_session):
    user = make_user(db_session, "analyst-test", "analyst")
    token = create_access_token(user.id, user.role, expires_delta=timedelta(seconds=-10))
    response = client.get("/api/v1/documents", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "token_expired"

