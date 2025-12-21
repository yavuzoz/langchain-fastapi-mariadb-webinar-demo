import pytest
from httpx import AsyncClient
from backend import app

@pytest.mark.asyncio
async def test_health_check():
    """Test health check endpoint."""
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    assert "vector_store" in data

@pytest.mark.asyncio
async def test_get_products_no_db():
    """Test /products endpoint when the database is unavailable."""
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        response = await ac.get("/products")
    assert response.status_code == 500
    data = response.json()
    assert "Database not available" in data["detail"]

@pytest.mark.asyncio
async def test_text_search_no_db():
    """Test /products/text-search endpoint when the database is unavailable."""
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        response = await ac.get("/products/text-search", params={"query": "example"})
    assert response.status_code == 500
    data = response.json()
    assert "Database not available" in data["detail"]

@pytest.mark.asyncio
async def test_ingest_products_no_vector_store():
    """Test /ingest-products endpoint when vector store is unavailable."""
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        response = await ac.post("/ingest-products", headers={"X-API-Key": "demo-key-123"})
    assert response.status_code == 500
    data = response.json()
    assert "Vector store not available" in data["detail"]

@pytest.mark.asyncio
async def test_search_products_no_vector_store():
    """Test /search-products endpoint when vector store is unavailable."""
    async with AsyncClient(app=app, base_url="http://testserver") as ac:
        response = await ac.get("/search-products", params={"search_query": "test", "k": 5}, headers={"X-API-Key": "demo-key-123"})
    assert response.status_code == 500
    data = response.json()
    assert "Vector store not available" in data["detail"]