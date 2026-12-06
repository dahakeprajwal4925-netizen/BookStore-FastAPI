
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models.user import User
from app.core.security import hash_password, create_access_token


# Separate in-memory SQLite test database
SQLALCHEMY_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# Override database dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def authenticated_client(client):
    # Create a customer user
    db = TestingSessionLocal()

    test_user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=hash_password("TestPassword123"),
        role="customer"
    )

    db.add(test_user)
    db.commit()
    db.refresh(test_user)

    user_id = test_user.id
    db.close()

    token = create_access_token(data={"sub": str(user_id)})

    # Create a separate client for the customer
    with TestClient(app) as customer_test_client:
        customer_test_client.headers.update({
            "Authorization": f"Bearer {token}"
        })
        yield customer_test_client


@pytest.fixture
def admin_client(client):
    # Create an admin user
    db = TestingSessionLocal()

    admin_user = User(
        username="admin",
        email="admin@example.com",
        hashed_password=hash_password("AdminPassword123"),
        role="admin"
    )

    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)

    user_id = admin_user.id
    db.close()

    token = create_access_token(data={"sub": str(user_id)})

    # Create a separate client for the admin
    with TestClient(app) as admin_test_client:
        admin_test_client.headers.update({
            "Authorization": f"Bearer {token}"
        })
        yield admin_test_client


@pytest.fixture
def db_session(client):
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
