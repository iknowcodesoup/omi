"""
Integration tests for V2 Conversations API.

Tests the complete request/response cycle without authentication.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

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


def test_list_conversations_empty(test_client):
    """Test listing conversations when database is empty."""
    response = test_client.get("/v2/conversations")
    assert response.status_code == 200
    assert response.json() == []


def test_create_conversation(test_client):
    """Test creating a new conversation."""
    conversation_data = {
        "id": "test-conv-1",
        "transcript_segments": [
            {"text": "Hello", "speaker": 0},
            {"text": "Hi there", "speaker": 1}
        ],
        "processing_status": "completed",
        "language": "en"
    }

    response = test_client.post("/v2/conversations", json=conversation_data)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] == "test-conv-1"
    assert data["language"] == "en"
    assert data["processing_status"] == "completed"
    assert len(data["transcript_segments"]) == 2


def test_get_conversation(test_client):
    """Test getting a specific conversation."""
    response = test_client.get("/v2/conversations/test-conv-1")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == "test-conv-1"
    assert data["language"] == "en"


def test_get_conversation_not_found(test_client):
    """Test getting a non-existent conversation."""
    response = test_client.get("/v2/conversations/nonexistent")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_list_conversations_with_data(test_client):
    """Test listing conversations returns data."""
    response = test_client.get("/v2/conversations?limit=10&offset=0")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1  # At least the one we created


def test_update_conversation(test_client):
    """Test updating a conversation."""
    update_data = {
        "processing_status": "processing",
        "structured": {
            "title": "Updated Title",
            "summary": "This is a test summary"
        }
    }

    response = test_client.patch("/v2/conversations/test-conv-1", json=update_data)
    assert response.status_code == 200

    data = response.json()
    assert data["processing_status"] == "processing"
    assert data["structured"]["title"] == "Updated Title"


def test_search_conversations(test_client):
    """Test searching conversations."""
    response = test_client.get("/v2/conversations/search/Hello")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)


def test_delete_conversation(test_client):
    """Test deleting a conversation."""
    response = test_client.delete("/v2/conversations/test-conv-1")
    assert response.status_code == 204

    # Verify deletion
    get_response = test_client.get("/v2/conversations/test-conv-1")
    assert get_response.status_code == 404


def test_no_authentication_required(test_client):
    """Test that no authentication header is required."""
    # Create conversation without auth header
    conversation_data = {
        "id": "test-no-auth",
        "language": "en"
    }

    response = test_client.post("/v2/conversations", json=conversation_data)
    assert response.status_code == 201

    # Get conversation without auth header
    response = test_client.get("/v2/conversations/test-no-auth")
    assert response.status_code == 200

    # Clean up
    test_client.delete("/v2/conversations/test-no-auth")
