
from app.models.user import User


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
