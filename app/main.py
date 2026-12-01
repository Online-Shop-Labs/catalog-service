
from typing import Optional
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, status

from app.models import Product, ProductCreate, ProductUpdate


app = FastAPI(
    title="CartNova Catalog Service",
    description="Product catalog API for the CartNova e-commerce platform.",
    version="1.0.0",
)

# Temporary in-memory storage.
# We will integrate a persistent database in a later phase.
products: dict[UUID, Product] = {}


@app.get("/health")
def health_check():
    return {
        "service": "catalog-service",
        "status": "healthy",
    }


@app.post(
    "/api/v1/products",
    response_model=Product,
    status_code=status.HTTP_201_CREATED,
)
def create_product(payload: ProductCreate):
    product = Product(**payload.model_dump())
    products[product.id] = product
    return product


@app.get("/api/v1/products", response_model=list[Product])
def list_products(
    q: Optional[str] = Query(default=None, min_length=1),
    category: Optional[str] = None,
):
    results = list(products.values())

    if q:
        search = q.casefold()
        results = [
            product
            for product in results
            if search in product.name.casefold()
            or search in product.description.casefold()
        ]

    if category:
        results = [
            product
            for product in results
            if product.category.casefold() == category.casefold()
        ]

    return results


@app.get("/api/v1/products/{product_id}", response_model=Product)
def get_product(product_id: UUID):
    product = products.get(product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return product


@app.put("/api/v1/products/{product_id}", response_model=Product)
def update_product(product_id: UUID, payload: ProductUpdate):
    product = products.get(product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    changes = payload.model_dump(exclude_unset=True)
    updated = product.model_copy(update=changes)

    products[product_id] = updated
    return updated


@app.delete(
    "/api/v1/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(product_id: UUID):
    if product_id not in products:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    del products[product_id]
    return None
