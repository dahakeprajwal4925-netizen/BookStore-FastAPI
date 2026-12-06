
# Test cases for Book API

# Test 1: Create a new book (Admin JWT required)
def test_create_book(admin_client):
    response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "Python Testing",
            "author": "Prajwal Dahake",
            "category": "Programming",
            "price": 499,
            "stock": 10
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Python Testing"


# Test 2: Get all books (Public endpoint)
def test_get_all_books(client):
    response = client.get("/api/v1/books/")

    assert response.status_code == 200
    assert response.json() == []


# Test 3: Get a book by ID (Public endpoint)
def test_get_book_by_id(admin_client):
    create_response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "FastAPI Basics",
            "author": "Prajwal Dahake",
            "category": "Programming",
            "price": 599,
            "stock": 5
        }
    )

    assert create_response.status_code == 201
    book_id = create_response.json()["id"]

    response = admin_client.get(f"/api/v1/books/{book_id}")

    assert response.status_code == 200
    assert response.json()["title"] == "FastAPI Basics"


# Test 4: Update complete book using PUT (Admin JWT required)
def test_update_book(admin_client):
    create_response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "Python Basics",
            "author": "Prajwal",
            "category": "Programming",
            "price": 499,
            "stock": 10
        }
    )

    assert create_response.status_code == 201
    book_id = create_response.json()["id"]

    response = admin_client.put(
        f"/api/v1/books/{book_id}",
        json={
            "title": "Advanced Python",
            "author": "Prajwal",
            "category": "Programming",
            "price": 799,
            "stock": 15
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Advanced Python"


# Test 5: Update selected fields using PATCH (Admin JWT required)
def test_partial_update_book(admin_client):
    create_response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "FastAPI Basics",
            "author": "Prajwal",
            "category": "Programming",
            "price": 499,
            "stock": 10
        }
    )

    assert create_response.status_code == 201
    book_id = create_response.json()["id"]

    response = admin_client.patch(
        f"/api/v1/books/{book_id}",
        json={"price": 899}
    )

    assert response.status_code == 200
    assert response.json()["price"] == 899
    assert response.json()["title"] == "FastAPI Basics"


# Test 6: Delete a book (Admin JWT required)
def test_delete_book(admin_client):
    create_response = admin_client.post(
        "/api/v1/books/",
        json={
            "title": "Delete Me",
            "author": "Prajwal",
            "category": "Programming",
            "price": 299,
            "stock": 5
        }
    )

    assert create_response.status_code == 201
    book_id = create_response.json()["id"]

    response = admin_client.delete(f"/api/v1/books/{book_id}")

    assert response.status_code == 200

    get_response = admin_client.get(f"/api/v1/books/{book_id}")
    assert get_response.status_code == 404


# Test 7: Creating a book without JWT should fail
def test_create_book_without_token(client):
    response = client.post(
        "/api/v1/books/",
        json={
            "title": "Unauthorized Book",
            "author": "Prajwal",
            "category": "Programming",
            "price": 399,
            "stock": 5
        }
    )

    assert response.status_code == 401
# Test 8: Customer cannot create a book
def test_customer_cannot_create_book(authenticated_client):
    response = authenticated_client.post(
        "/api/v1/books/",
        json={
            "title": "Customer Attempt",
            "author": "Prajwal",
            "category": "Programming",
            "price": 399,
            "stock": 5
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )


def test_get_book_not_found(client):
    response = client.get("/api/v1/books/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found"


def test_get_books_search_by_author(client):
    response = client.get(
        "/api/v1/books/",
        params={"search": "Robert"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_books_filter_by_category(client):
    response = client.get(
        "/api/v1/books/",
        params={"category": "Programming"}
    )

    assert response.status_code == 200


def test_get_books_price_range(client):
    response = client.get(
        "/api/v1/books/",
        params={"min_price": 100, "max_price": 1000}
    )

    assert response.status_code == 200


def test_get_books_sort_descending(client):
    response = client.get(
        "/api/v1/books/",
        params={"sort_by": "price", "order": "desc"}
    )

    assert response.status_code == 200


def test_update_book_not_found(admin_client):
    response = admin_client.put(
        "/api/v1/books/9999",
        json={
            "title": "Test Book",
            "author": "Test Author",
            "price": 500,
            "stock": 10,
            "category": "Programming"
        }
    )

    assert response.status_code == 404


def test_patch_book_not_found(admin_client):
    response = admin_client.patch(
        "/api/v1/books/9999",
        json={"title": "Updated Title"}
    )

    assert response.status_code == 404


def test_delete_book_not_found(admin_client):
    response = admin_client.delete("/api/v1/books/9999")

    assert response.status_code == 404

