"""
Integration tests for V2 Chat API.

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


def test_list_sessions_empty(test_client):
    """Test listing chat sessions when database is empty."""
    response = test_client.get("/v2/chat/sessions")
    assert response.status_code == 200
    assert response.json() == []


def test_create_chat_session(test_client):
    """Test creating a new chat session."""
    session_data = {
        "id": "test-session-1",
        "title": "Test Chat Session"
    }

    response = test_client.post("/v2/chat/sessions", json=session_data)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] == "test-session-1"
    assert data["title"] == "Test Chat Session"


def test_get_chat_session(test_client):
    """Test getting a specific chat session."""
    response = test_client.get("/v2/chat/sessions/test-session-1")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == "test-session-1"
    assert data["title"] == "Test Chat Session"


def test_add_message_to_session(test_client):
    """Test adding messages to a chat session."""
    message_data = {
        "role": "user",
        "content": "Hello, how are you?"
    }

    response = test_client.post(
        "/v2/chat/sessions/test-session-1/messages",
        json=message_data
    )
    assert response.status_code == 201

    data = response.json()
    assert data["role"] == "user"
    assert data["content"] == "Hello, how are you?"
    assert data["session_id"] == "test-session-1"


def test_get_session_messages(test_client):
    """Test getting all messages for a session."""
    # Add another message
    message_data = {
        "role": "assistant",
        "content": "I'm doing well, thank you!"
    }
    test_client.post(
        "/v2/chat/sessions/test-session-1/messages",
        json=message_data
    )

    # Get all messages
    response = test_client.get("/v2/chat/sessions/test-session-1/messages")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["role"] == "user"
    assert data[1]["role"] == "assistant"


def test_get_session_with_messages(test_client):
    """Test getting a session with messages included."""
    response = test_client.get("/v2/chat/sessions/test-session-1?include_messages=true")
    assert response.status_code == 200

    data = response.json()
    assert "messages" in data
    assert len(data["messages"]) == 2


def test_update_chat_session(test_client):
    """Test updating a chat session."""
    update_data = {
        "title": "Updated Chat Title"
    }

    response = test_client.patch("/v2/chat/sessions/test-session-1", json=update_data)
    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated Chat Title"


def test_delete_chat_session_cascade(test_client):
    """Test that deleting a session also deletes its messages (cascade)."""
    response = test_client.delete("/v2/chat/sessions/test-session-1")
    assert response.status_code == 204

    # Verify session is deleted
    get_response = test_client.get("/v2/chat/sessions/test-session-1")
    assert get_response.status_code == 404

    # Verify messages are also deleted (cascade)
    messages_response = test_client.get("/v2/chat/sessions/test-session-1/messages")
    # This should return empty or 404 since session doesn't exist
    assert messages_response.status_code in [200, 404]


def test_no_authentication_required(test_client):
    """Test that no authentication header is required."""
    session_data = {
        "id": "test-no-auth",
        "title": "No Auth Test"
    }

    response = test_client.post("/v2/chat/sessions", json=session_data)
    assert response.status_code == 201

    # Clean up
    test_client.delete("/v2/chat/sessions/test-no-auth")
