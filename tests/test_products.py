
import pytest
from fastapi.testclient import TestClient

from app.main import app, products


@pytest.fixture
def client():
    products.clear()

    with TestClient(app) as test_client:
        yield test_client

    products.clear()


@pytest.fixture
def sample_product():
    return {
        "name": "Wireless Mouse",
        "description": "Ergonomic wireless mouse",
        "price": 799.99,
        "category": "Electronics",
        "stock": 25,
    }


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "service": "catalog-service",
        "status": "healthy",
    }


def test_create_product(client, sample_product):
    response = client.post(
        "/api/v1/products",
        json=sample_product,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == sample_product["name"]
    assert data["price"] == sample_product["price"]
    assert data["category"] == sample_product["category"]
    assert "id" in data


def test_list_products(client, sample_product):
    client.post("/api/v1/products", json=sample_product)

    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_products(client, sample_product):
    client.post("/api/v1/products", json=sample_product)

    response = client.get(
        "/api/v1/products",
        params={"q": "wireless"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Wireless Mouse"


def test_filter_products_by_category(client, sample_product):
    client.post("/api/v1/products", json=sample_product)

    response = client.get(
        "/api/v1/products",
        params={"category": "Electronics"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_product_by_id(client, sample_product):
    create_response = client.post(
        "/api/v1/products",
        json=sample_product,
    )

    product_id = create_response.json()["id"]

    response = client.get(f"/api/v1/products/{product_id}")

    assert response.status_code == 200
    assert response.json()["id"] == product_id


def test_update_product(client, sample_product):
    create_response = client.post(
        "/api/v1/products",
        json=sample_product,
    )

    product_id = create_response.json()["id"]

    response = client.put(
        f"/api/v1/products/{product_id}",
        json={"price": 699.99, "stock": 30},
    )

    assert response.status_code == 200
    assert response.json()["price"] == 699.99
    assert response.json()["stock"] == 30


def test_delete_product(client, sample_product):
    create_response = client.post(
        "/api/v1/products",
        json=sample_product,
    )

    product_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/products/{product_id}")

    assert response.status_code == 204

    get_response = client.get(f"/api/v1/products/{product_id}")
    assert get_response.status_code == 404


def test_create_product_with_invalid_price(client, sample_product):
    sample_product["price"] = -100

    response = client.post(
        "/api/v1/products",
        json=sample_product,
    )

    assert response.status_code == 422


def test_get_nonexistent_product(client):
    response = client.get(
        "/api/v1/products/00000000-0000-0000-0000-000000000001"
    )

    assert response.status_code == 404
