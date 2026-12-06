from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import Mock, AsyncMock, patch
import pytest

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "<html" in response.text.lower()


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_session_check_endpoint():
    response = client.get("/session-check")

    assert response.status_code == 200
    assert response.json()["human_verified"] is False



import pytest
from unittest.mock import AsyncMock, patch


def test_session_check_without_verification(client):
    response = client.get("/session-check")

    assert response.status_code == 200
    assert response.json() == {
        "human_verified": False,
        "session_exists": False
    }


def test_store_redirects_without_verification(client):
    response = client.get("/store", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_verify_human_without_secret_key(client, monkeypatch):
    monkeypatch.delenv("TURNSTILE_SECRET_KEY", raising=False)

    response = client.post(
        "/verify-human",
        json={"token": "test-token"}
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Turnstile secret key is not configured."
    )



def test_verify_human_success(client, monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "test-secret")

    mock_response = Mock()
    mock_response.json.return_value = {"success": True}

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post.return_value = mock_response

    with patch("app.main.httpx.AsyncClient", return_value=mock_client):
        response = client.post(
            "/verify-human",
            json={"token": "valid-test-token"}
        )

    assert response.status_code == 200
    assert response.json()["success"] is True

    session_response = client.get("/session-check")
    assert session_response.json()["human_verified"] is True

    # Test: Verified user can access the BookStore page
    store_response = client.get("/store")

    assert store_response.status_code == 200
    assert "text/html" in store_response.headers["content-type"]

def test_verify_human_failure(client, monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "test-secret")

    mock_response = Mock()
    mock_response.json.return_value = {"success": False}

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post.return_value = mock_response

    with patch("app.main.httpx.AsyncClient", return_value=mock_client):
        response = client.post(
            "/verify-human",
            json={"token": "invalid-test-token"}
        )

    assert response.status_code == 200
    assert response.json()["success"] is False

from unittest.mock import MagicMock, patch

from app.database import get_db


def test_get_db_closes_session():
    mock_db = MagicMock()

    with patch("app.database.SessionLocal", return_value=mock_db):
        generator = get_db()

        db = next(generator)

        assert db is mock_db

        with pytest.raises(StopIteration):
            next(generator)

        mock_db.close.assert_called_once()


def test_get_db_closes_session_after_exception():
    mock_db = MagicMock()

    with patch("app.database.SessionLocal", return_value=mock_db):
        generator = get_db()

        next(generator)

        with pytest.raises(ValueError):
            generator.throw(ValueError("Test database error"))

        mock_db.close.assert_called_once()
