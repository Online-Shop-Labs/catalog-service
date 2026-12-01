
# CartNova Catalog Service

The Catalog Service is a Python-based REST API responsible for managing products in the CartNova e-commerce platform.

## Technology Stack

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- PyTest
- Docker

## Features

- Product creation
- Product listing
- Product search
- Product category filtering
- Retrieve product by ID
- Update product details
- Delete products
- Health check endpoint
- Automated API tests

## Project Structure

```text
catalog-service/
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── models.py
├── tests/
│   └── test_products.py
├── .gitignore
├── pytest.ini
└── requirements.txt
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/v1/products` | Create product |
| GET | `/api/v1/products` | List products |
| GET | `/api/v1/products?q=mouse` | Search products |
| GET | `/api/v1/products?category=Electronics` | Filter by category |
| GET | `/api/v1/products/{id}` | Retrieve product |
| PUT | `/api/v1/products/{id}` | Update product |
| DELETE | `/api/v1/products/{id}` | Delete product |

## Run Locally

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

API documentation:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/health

## Run Automated Tests

```bash
python -m pytest
```

## Docker

A Dockerfile and container build pipeline will be added in the next implementation phase.

## Current Storage

The initial implementation uses in-memory storage for demonstration purposes. Product data resets when the application restarts. Persistent database integration will be added in a later phase.

## CI/CD

The service will be integrated with the CartNova Jenkins CI/CD pipeline for:

- Dependency installation
- Automated unit testing
- SonarQube code quality analysis
- Trivy security scanning
- Docker image building
- Amazon ECR image publishing
- Kubernetes deployment

## Project

CartNova — End-to-End DevOps Implementation.
