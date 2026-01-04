"""
Integration tests for V2 Memories API.

Tests the complete request/response cycle without authentication.
"""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database.sql_connection import init_database, get_database_engine


@pytest.fixture(scope="module")
def test_client():
    """Create a test client with in-memory database."""
    # Initialize in-memory database for testing
    engine = get_database_engine(database_type="sqlite", database_path=":memory:")
    init_database(engine)

    client = TestClient(app)
    yield client


def test_list_memories_empty(test_client):
    """Test listing memories when database is empty."""
    response = test_client.get("/v2/memories")
    assert response.status_code == 200
    assert response.json() == []


def test_create_memory(test_client):
    """Test creating a new memory."""
    memory_data = {
        "id": "test-mem-1",
        "structured_data": {
            "content": "User likes coffee",
            "type": "preference"
        },
        "category": "preference"
    }

    response = test_client.post("/v2/memories", json=memory_data)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] == "test-mem-1"
    assert data["category"] == "preference"
    assert data["structured_data"]["content"] == "User likes coffee"


def test_get_memory(test_client):
    """Test getting a specific memory."""
    response = test_client.get("/v2/memories/test-mem-1")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == "test-mem-1"
    assert data["category"] == "preference"


def test_get_memory_not_found(test_client):
    """Test getting a non-existent memory."""
    response = test_client.get("/v2/memories/nonexistent")
    assert response.status_code == 404


def test_list_memories_with_filter(test_client):
    """Test listing memories with category filter."""
    # Create another memory with different category
    memory_data = {
        "id": "test-mem-2",
        "structured_data": {"content": "User was born in 1990"},
        "category": "fact"
    }
    test_client.post("/v2/memories", json=memory_data)

    # Filter by category
    response = test_client.get("/v2/memories?category=preference")
    assert response.status_code == 200

    data = response.json()
    assert all(m["category"] == "preference" for m in data)


def test_update_memory(test_client):
    """Test updating a memory."""
    update_data = {
        "structured_data": {
            "content": "User really loves coffee",
            "type": "preference",
            "strength": "high"
        }
    }

    response = test_client.patch("/v2/memories/test-mem-1", json=update_data)
    assert response.status_code == 200

    data = response.json()
    assert data["structured_data"]["content"] == "User really loves coffee"
    assert data["structured_data"]["strength"] == "high"


def test_search_memories(test_client):
    """Test searching memories."""
    response = test_client.get("/v2/memories/search/coffee")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_delete_memory(test_client):
    """Test deleting a memory."""
    response = test_client.delete("/v2/memories/test-mem-1")
    assert response.status_code == 204

    # Verify deletion
    get_response = test_client.get("/v2/memories/test-mem-1")
    assert get_response.status_code == 404


def test_no_authentication_required(test_client):
    """Test that no authentication header is required."""
    memory_data = {
        "id": "test-no-auth",
        "structured_data": {"content": "Test"}
    }

    response = test_client.post("/v2/memories", json=memory_data)
    assert response.status_code == 201

    # Clean up
    test_client.delete("/v2/memories/test-no-auth")
