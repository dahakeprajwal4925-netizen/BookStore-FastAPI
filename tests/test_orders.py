
# tests/test_orders.py

# Helper function to create a book
def create_test_book(authenticated_client, stock=10, price=500):
    response = authenticated_client.post(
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


# Helper function to create an order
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
def test_create_order(authenticated_client):
    book = create_test_book(authenticated_client)
    response = create_test_order(authenticated_client, book["id"], 2)

    assert response.status_code == 201
    assert response.json()["status"] == "Pending"
    assert response.json()["total_amount"] == 1000


# Test 2: Get all orders
def test_get_all_orders(authenticated_client):
    book = create_test_book(authenticated_client)
    create_test_order(authenticated_client, book["id"])

    response = authenticated_client.get("/api/v1/orders/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 3: Get order by ID
def test_get_order_by_id(authenticated_client):
    book = create_test_book(authenticated_client)
    order_response = create_test_order(authenticated_client, book["id"])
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
def test_create_order_with_insufficient_stock(authenticated_client):
    book = create_test_book(authenticated_client, stock=1)

    response = create_test_order(
        authenticated_client, book["id"], quantity=2
    )

    assert response.status_code == 400
    assert "Insufficient stock" in response.json()["detail"]


# Test 6: Reduce stock after order
def test_order_reduces_book_stock(authenticated_client):
    book = create_test_book(authenticated_client, stock=10)

    create_test_order(authenticated_client, book["id"], quantity=3)

    response = authenticated_client.get(
        f"/api/v1/books/{book['id']}"
    )

    assert response.status_code == 200
    assert response.json()["stock"] == 7


# Test 7: Cancel an order
def test_cancel_order(authenticated_client):
    book = create_test_book(authenticated_client, stock=10)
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
def test_cancel_order_restores_stock(authenticated_client):
    book = create_test_book(authenticated_client, stock=10)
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


# Test 9: Reject cancellation after shipping
def test_cannot_cancel_shipped_order(authenticated_client):
    book = create_test_book(authenticated_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    authenticated_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Confirmed"}
    )

    authenticated_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Shipped"}
    )

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/cancel"
    )

    assert response.status_code == 400
    assert "Cannot cancel an order" in response.json()["detail"]


# Test 10: Reject invalid status transition
def test_invalid_order_status_transition(authenticated_client):
    book = create_test_book(authenticated_client)
    order_response = create_test_order(
        authenticated_client, book["id"]
    )
    order_id = order_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "Delivered"}
    )

    assert response.status_code == 400
    assert "Cannot change order status" in response.json()["detail"]


# Test 11: Reject duplicate book IDs
def test_duplicate_books_in_order(authenticated_client):
    book = create_test_book(authenticated_client)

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
def test_get_orders_without_token(client):
    response = client.get("/api/v1/orders/")
    assert response.status_code == 401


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