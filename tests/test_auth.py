import pytest
from app.models.user import User
from app.core.security import create_access_token

def test_register_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201
    assert response.json()["username"] == "testuser"
    assert response.json()["email"] == "test@example.com"
    assert "hashed_password" not in response.json()


def test_register_duplicate_email(client):
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPassword123"
    }

    client.post("/api/v1/auth/register", json=user_data)

    response = client.post("/api/v1/auth/register", json=user_data)

    assert response.status_code == 409


def test_login_user(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_login_unknown_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 401


def test_get_profile_without_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_get_profile_with_token(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["username"] == "testuser"
    assert response.json()["email"] == "test@example.com"


def test_login_inactive_user(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "inactiveuser",
            "email": "inactive@example.com",
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == "inactive@example.com"
    ).first()

    assert user is not None

    user.is_active = False
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"


def test_oauth2_token_login(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "oauthuser",
            "email": "oauth@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/token",
        data={
            "username": "oauth@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_oauth2_token_wrong_password(client):
    response = client.post(
        "/api/v1/auth/token",
        data={
            "username": "unknown@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_oauth2_token_inactive_user(client, db_session):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "inactiveoauth",
            "email": "inactiveoauth@example.com",
            "password": "TestPassword123"
        }
    )

    user = db_session.query(User).filter(
        User.email == "inactiveoauth@example.com"
    ).first()

    assert user is not None

    user.is_active = False
    db_session.commit()

    response = client.post(
        "/api/v1/auth/token",
        data={
            "username": "inactiveoauth@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"

from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from fastapi import HTTPException
from unittest.mock import MagicMock


def test_get_current_user_missing_sub():
    db = MagicMock()

    token = create_access_token(data={"role": "customer"})

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=token, db=db)

    assert exc.value.status_code == 401


def test_get_current_user_invalid_user_id():
    db = MagicMock()

    token = create_access_token(data={"sub": "invalid-id"})

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=token, db=db)

    assert exc.value.status_code == 401


def test_get_current_user_nonexistent_user():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    token = create_access_token(data={"sub": "999"})

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=token, db=db)

    assert exc.value.status_code == 401


def test_get_current_user_inactive_user():
    db = MagicMock()

    inactive_user = User(
        username="inactive",
        email="inactive@example.com",
        hashed_password="hashed-password",
        role="customer",
        is_active=False
    )

    db.query.return_value.filter.return_value.first.return_value = inactive_user

    token = create_access_token(data={"sub": "1"})

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=token, db=db)

    assert exc.value.status_code == 403
    assert exc.value.detail == "Inactive user"


def test_require_role_forbidden():
    customer = User(
        username="customer",
        email="customer@example.com",
        hashed_password="hashed-password",
        role="customer"
    )

    role_checker = require_role("admin")

    with pytest.raises(HTTPException) as exc:
        role_checker(current_user=customer)

    assert exc.value.status_code == 403


def test_require_role_allowed():
    admin = User(
        username="admin",
        email="admin@example.com",
        hashed_password="hashed-password",
        role="admin"
    )

    role_checker = require_role("admin")

    result = role_checker(current_user=admin)

    assert result is admin

# Test: Handle database failure during user registration
def test_register_user_database_error(client, monkeypatch):
    from sqlalchemy.orm import Session

    def mock_commit(self):
        raise Exception("Database failure")

    monkeypatch.setattr(Session, "commit", mock_commit)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "NewPassword123"
        }
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "User registration failed"
# Test: Verify a valid JWT access token
def test_verify_access_token():
    from app.core.security import (
        create_access_token,
        verify_access_token
    )

    token = create_access_token(
        data={"sub": "1", "role": "customer"}
    )

    payload = verify_access_token(token)

    assert payload["sub"] == "1"
    assert payload["role"] == "customer"



# Test: Missing JWT secret key during application startup
def test_missing_jwt_secret_key():
    import os
    import subprocess
    import sys

    env = os.environ.copy()
    env.pop("JWT_SECRET_KEY", None)

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            """
import os
from unittest.mock import patch

with patch("dotenv.load_dotenv"):
    import app.core.security
"""
        ],
        env=env,
        capture_output=True,
        text=True
    )

    assert result.returncode != 0
    assert "JWT_SECRET_KEY is missing" in result.stderr