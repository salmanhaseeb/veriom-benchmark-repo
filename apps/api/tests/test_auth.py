from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login


def test_register_creates_user(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-9", "full_name": "New User"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new-user@example.com"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email_is_rejected(client: TestClient) -> None:
    register_and_login(client, email="dup@example.com")
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "another-password-1", "full_name": "Someone Else"},
    )
    assert response.status_code == 409


def test_login_with_correct_credentials_returns_tokens(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "login@example.com", "password": "correct-horse-battery-9", "full_name": "Login User"},
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": "login@example.com", "password": "correct-horse-battery-9"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


def test_login_with_wrong_password_is_rejected(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "wrongpw@example.com", "password": "correct-horse-battery-9", "full_name": "User"},
    )
    response = client.post("/api/v1/auth/login", json={"email": "wrongpw@example.com", "password": "wrong-password"})
    assert response.status_code == 401


def test_login_with_unknown_email_gives_same_error_as_wrong_password(client: TestClient) -> None:
    response = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "whatever-1234"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_password_is_never_stored_in_plaintext(client: TestClient, db_session) -> None:
    from app.repositories.user_repository import UserRepository

    client.post(
        "/api/v1/auth/register",
        json={"email": "hash-check@example.com", "password": "correct-horse-battery-9", "full_name": "User"},
    )
    user = UserRepository(db_session).get_by_email("hash-check@example.com")
    assert user is not None
    assert user.password_hash != "correct-horse-battery-9"
    assert user.password_hash.startswith("$2b$")


def test_get_me_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_me_returns_current_user(client: TestClient) -> None:
    session = register_and_login(client, email="me@example.com")
    response = client.get("/api/v1/auth/me", headers=auth_headers(session["access_token"]))
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_invalid_token_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me", headers=auth_headers("not-a-real-token"))
    assert response.status_code == 401


def test_password_reset_request_does_not_leak_account_existence(client: TestClient) -> None:
    known = client.post("/api/v1/auth/password-reset/request", json={"email": "unknown@example.com"})
    register_and_login(client, email="known@example.com")
    registered = client.post("/api/v1/auth/password-reset/request", json={"email": "known@example.com"})

    assert known.status_code == registered.status_code == 202
    assert known.json() == registered.json()


def test_password_reset_confirm_changes_password(client: TestClient, db_session) -> None:
    from app.services.auth_service import AuthService

    register_and_login(client, email="reset@example.com")

    # In production the reset token is delivered by email; there is no email
    # transport to intercept in tests, so the token is minted directly via
    # the service layer that `/password-reset/request` also calls internally.
    reset_token = AuthService(db_session).request_password_reset(email="reset@example.com")
    assert reset_token is not None

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": reset_token, "new_password": "brand-new-password-1"}
    )
    assert confirm.status_code == 204

    old_password_login = client.post(
        "/api/v1/auth/login", json={"email": "reset@example.com", "password": "correct-horse-battery-9"}
    )
    assert old_password_login.status_code == 401

    new_password_login = client.post(
        "/api/v1/auth/login", json={"email": "reset@example.com", "password": "brand-new-password-1"}
    )
    assert new_password_login.status_code == 200
