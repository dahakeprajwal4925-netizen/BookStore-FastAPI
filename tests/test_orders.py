from tests.conftest import TestingSessionLocal

# Helper function to create a book using Admin
def create_test_book(admin_client, stock=10, price=500):
    response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "Test Python Book",
            "author": "Prajwal",
            "category": "Programming",
            "price": price,
            "stock": stock
        }
    )

    assert response.status_code == 201
    return response.json()


# Helper function to create an order using Customer
def create_test_order(client, book_id, quantity=2):
    return client.post(
        "/api/v1/orders/",
        json={
            "customer_name": "Test Customer",
            "email": "test@example.com",
            "phone": "9876543210",
            "address": "Nanded, Maharashtra",
            "items": [
                {
                    "book_id": book_id,
                    "quantity": quantity
                }
            ]
        }
    )


# Test 1: Create an order
def test_create_order(authenticated_client, admin_client):
    book = create_test_book(admin_client)

    response = create_test_order(
        authenticated_client, book["id"], 2
    )

    assert response.status_code == 201
    assert response.json()["status"] == "Pending"
    assert response.json()["total_amount"] == 1000


# Test 2: Customer can view their own orders
def test_get_all_orders(authenticated_client, admin_client):
    book = create_test_book(admin_client)
    create_test_order(authenticated_client, book["id"])

    response = authenticated_client.get("/api/v1/orders/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 3: Customer can view their own order
def test_get_order_by_id(authenticated_client, admin_client):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = authenticated_client.get(
        f"/api/v1/orders/{order_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == order_id


# Test 4: Reject nonexistent book
def test_create_order_with_invalid_book(authenticated_client):
    response = create_test_order(authenticated_client, 9999)

    assert response.status_code == 404


# Test 5: Reject insufficient stock
def test_create_order_with_insufficient_stock(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client, stock=1)

    response = create_test_order(
        authenticated_client, book["id"], quantity=2
    )

    assert response.status_code == 400
    assert "Insufficient stock" in response.json()["detail"]


# Test 6: Reduce stock after order
def test_order_reduces_book_stock(authenticated_client, admin_client):
    book = create_test_book(admin_client, stock=10)

    create_test_order(
        authenticated_client, book["id"], quantity=3
    )

    response = authenticated_client.get(
        f"/api/v1/books/{book['id']}"
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 7


# Test 7: Customer can cancel their own order
def test_cancel_order(authenticated_client, admin_client):
    book = create_test_book(admin_client, stock=10)
    order_response = create_test_order(
        authenticated_client, book["id"], quantity=2
    )
    order_id = order_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Cancelled"


# Test 8: Restore stock after cancellation
def test_cancel_order_restores_stock(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client, stock=10)
    order_response = create_test_order(
        authenticated_client, book["id"], quantity=3
    )
    order_id = order_response.json()["id"]

    authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    response = authenticated_client.get(
        f"/api/v1/books/{book['id']}"
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 10


# Test 9: Customer cannot update order status
def test_customer_cannot_update_order_status(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Confirmed"}
    )

    assert response.status_code == 403


# Test 10: Admin can update order status
def test_admin_can_update_order_status(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = admin_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Confirmed"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Confirmed"


# Test 11: Reject invalid status transition
def test_invalid_order_status_transition(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = admin_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Delivered"}
    )

    assert response.status_code == 400
    assert "Cannot change order status" in response.json()["detail"]


# Test 12: Reject cancellation after shipping
def test_cannot_cancel_shipped_order(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    admin_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Confirmed"}
    )

    admin_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Shipped"}
    )

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 400
    assert "Cannot cancel an order" in response.json()["detail"]


# Test 13: Reject duplicate book IDs
def test_duplicate_books_in_order(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)

    response = authenticated_client.post(
        "/api/v1/orders/",
        json={
            "customer_name": "Test Customer",
            "email": "test@example.com",
            "phone": "9876543210",
            "address": "Nanded, Maharashtra",
            "items": [
                {"book_id": book["id"], "quantity": 1},
                {"book_id": book["id"], "quantity": 2}
            ]
        }
    )

    assert response.status_code == 422


# Test 14: Customer cannot view another customer's order

def test_customer_cannot_view_another_users_order(
    authenticated_client, admin_client, db_session
):
    from app.models.user import User
    from app.core.security import hash_password, create_access_token
    from fastapi.testclient import TestClient
    from app.main import app

    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    second_user = User(
        username="seconduser",
        email="second@example.com",
        hashed_password=hash_password("SecondPassword123"),
        role="customer"
    )

    db_session.add(second_user)
    db_session.commit()
    db_session.refresh(second_user)

    token = create_access_token(
        data={"sub": str(second_user.id)}
    )

    with TestClient(app) as second_client:
        second_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        response = second_client.get(
            f"/api/v1/orders/{order_id}"
        )

    assert response.status_code == 404

# Test 15: Customer cannot cancel another customer's order

def test_customer_cannot_cancel_another_users_order(
    authenticated_client, admin_client, db_session
):
    from app.models.user import User
    from app.core.security import hash_password, create_access_token
    from fastapi.testclient import TestClient
    from app.main import app

    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    second_user = User(
        username="seconduser",
        email="second@example.com",
        hashed_password=hash_password("SecondPassword123"),
        role="customer"
    )

    db_session.add(second_user)
    db_session.commit()
    db_session.refresh(second_user)

    token = create_access_token(
        data={"sub": str(second_user.id)}
    )

    with TestClient(app) as second_client:
        second_client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        response = second_client.patch(
            f"/api/v1/orders/{order_id}/cancel"
        )

    assert response.status_code == 404


# Test 16: Customer cannot view orders without token
def test_get_orders_without_token(client):
    response = client.get("/api/v1/orders/")

    assert response.status_code == 401


# Test 17: Customer cannot create orders without token
def test_create_order_without_token(client):
    response = client.post(
        "/api/v1/orders/",
        json={
            "customer_name": "Test Customer",
            "email": "test@example.com",
            "phone": "9876543210",
            "address": "Test Address",
            "items": []
        }
    )

    assert response.status_code == 401

# Test 18: Admin can view all orders
def test_admin_can_view_all_orders(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    create_test_order(authenticated_client, book["id"])

    response = admin_client.get("/api/v1/orders/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 19: Return 404 for nonexistent order
def test_get_nonexistent_order(authenticated_client):
    response = authenticated_client.get("/api/v1/orders/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


# Test 20: Admin cannot update nonexistent order
def test_update_nonexistent_order_status(admin_client):
    response = admin_client.patch(
        "/api/v1/orders/9999/status",
        json={"status": "Confirmed"}
    )

    assert response.status_code == 404


# Test 21: Return 404 when cancelling nonexistent order
def test_cancel_nonexistent_order(authenticated_client):
    response = authenticated_client.patch(
        "/api/v1/orders/9999/cancel"
    )

    assert response.status_code == 404

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError


# Test 22: Handle database error while creating an order
def test_create_order_database_error(
    authenticated_client, admin_client, monkeypatch
):
    book = create_test_book(admin_client)

    def mock_commit(self):
        raise SQLAlchemyError("Database failure")

    monkeypatch.setattr(Session, "commit", mock_commit)

    response = create_test_order(
        authenticated_client, book["id"]
    )

    assert response.status_code == 500
    assert "database error" in response.json()["detail"]


# Test 23: Handle database error while updating order status
def test_update_order_status_database_error(
    authenticated_client, admin_client, monkeypatch
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    def mock_commit(self):
        raise SQLAlchemyError("Database failure")

    monkeypatch.setattr(Session, "commit", mock_commit)

    response = admin_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Confirmed"}
    )

    assert response.status_code == 500
    assert "database error" in response.json()["detail"]


# Test 24: Handle database error while cancelling an order
def test_cancel_order_database_error(
    authenticated_client, admin_client, monkeypatch
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    def mock_commit(self):
        raise SQLAlchemyError("Database failure")

    monkeypatch.setattr(Session, "commit", mock_commit)

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 500
    assert "database error" in response.json()["detail"]

# Test 25: Customer cannot cancel an already cancelled order
def test_cancel_already_cancelled_order(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    first_response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )
    assert first_response.status_code == 200

    second_response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Order is already cancelled"


# Test 26: Admin can cancel another customer's order
def test_admin_can_cancel_customer_order(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = admin_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Cancelled"


# Test 27: Admin can view a customer's order
def test_admin_can_view_customer_order(
    authenticated_client, admin_client
):
    book = create_test_book(admin_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = admin_client.get(
        f"/api/v1/orders/{order_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == order_id

# Test 28: Handle missing book while cancelling an order
def test_cancel_order_when_book_is_missing(
    authenticated_client, admin_client, db_session
):
    from app.models.book import Book

    book_data = create_test_book(admin_client)

    order_response = create_test_order(
        authenticated_client, book_data["id"]
    )
    order_id = order_response.json()["id"]

    book = db_session.query(Book).filter(
        Book.id == book_data["id"]
    ).first()

    db_session.delete(book)
    db_session.commit()

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        f"Book with ID {book_data['id']} not found"
    )
