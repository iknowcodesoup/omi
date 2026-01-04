"""
Standalone integration tests for V2 API (single-user, no auth).

This test file doesn't require Firebase or the integration conftest.
Run with: python -m pytest backend/tests/test_v2_api_standalone.py -v
"""

import pytest
import sys
import os

# Add backend to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.sql_models.models import Base
from database.sql_connection import get_db_session


# Create a test database engine
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# Create tables
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


# Import app after setting up database
from main import app

# Override the dependency
app.dependency_overrides[get_db_session] = override_get_db

# Create test client
client = TestClient(app)


# ==================== Conversations Tests ====================


def test_v2_conversations_crud():
    """Test complete CRUD cycle for conversations."""
    # Create
    conversation_data = {
        "id": "test-conv-1",
        "transcript_segments": [{"text": "Hello", "speaker": 0}],
        "language": "en"
    }
    response = client.post("/v2/conversations", json=conversation_data)
    assert response.status_code == 201
    assert response.json()["id"] == "test-conv-1"

    # Read (get)
    response = client.get("/v2/conversations/test-conv-1")
    assert response.status_code == 200
    assert response.json()["language"] == "en"

    # Read (list)
    response = client.get("/v2/conversations")
    assert response.status_code == 200
    assert len(response.json()) >= 1

    # Update
    response = client.patch(
        "/v2/conversations/test-conv-1",
        json={"processing_status": "completed"}
    )
    assert response.status_code == 200
    assert response.json()["processing_status"] == "completed"

    # Delete
    response = client.delete("/v2/conversations/test-conv-1")
    assert response.status_code == 204

    # Verify deletion
    response = client.get("/v2/conversations/test-conv-1")
    assert response.status_code == 404


def test_v2_conversations_no_auth():
    """Test that conversations API works without authentication."""
    # No Authorization header provided
    conversation_data = {"id": "test-no-auth", "language": "en"}
    response = client.post("/v2/conversations", json=conversation_data)
    assert response.status_code == 201

    # Clean up
    client.delete("/v2/conversations/test-no-auth")


# ==================== Memories Tests ====================


def test_v2_memories_crud():
    """Test complete CRUD cycle for memories."""
    # Create
    memory_data = {
        "id": "test-mem-1",
        "structured_data": {"content": "User likes coffee"},
        "category": "preference"
    }
    response = client.post("/v2/memories", json=memory_data)
    assert response.status_code == 201
    assert response.json()["id"] == "test-mem-1"

    # Read (get)
    response = client.get("/v2/memories/test-mem-1")
    assert response.status_code == 200
    assert response.json()["category"] == "preference"

    # Read (list)
    response = client.get("/v2/memories")
    assert response.status_code == 200
    assert len(response.json()) >= 1

    # Read (list with filter)
    response = client.get("/v2/memories?category=preference")
    assert response.status_code == 200

    # Update
    response = client.patch(
        "/v2/memories/test-mem-1",
        json={"structured_data": {"content": "User really loves coffee"}}
    )
    assert response.status_code == 200

    # Delete
    response = client.delete("/v2/memories/test-mem-1")
    assert response.status_code == 204


# ==================== Chat Tests ====================


def test_v2_chat_sessions_crud():
    """Test complete CRUD cycle for chat sessions."""
    # Create session
    session_data = {"id": "test-session-1", "title": "Test Chat"}
    response = client.post("/v2/chat/sessions", json=session_data)
    assert response.status_code == 201
    assert response.json()["id"] == "test-session-1"

    # Add messages
    message1 = {"role": "user", "content": "Hello"}
    response = client.post("/v2/chat/sessions/test-session-1/messages", json=message1)
    assert response.status_code == 201

    message2 = {"role": "assistant", "content": "Hi there!"}
    response = client.post("/v2/chat/sessions/test-session-1/messages", json=message2)
    assert response.status_code == 201

    # Get messages
    response = client.get("/v2/chat/sessions/test-session-1/messages")
    assert response.status_code == 200
    assert len(response.json()) == 2

    # Get session with messages
    response = client.get("/v2/chat/sessions/test-session-1?include_messages=true")
    assert response.status_code == 200
    assert len(response.json()["messages"]) == 2

    # Update session
    response = client.patch(
        "/v2/chat/sessions/test-session-1",
        json={"title": "Updated Title"}
    )
    assert response.status_code == 200

    # Delete session (cascade deletes messages)
    response = client.delete("/v2/chat/sessions/test-session-1")
    assert response.status_code == 204


# ==================== Settings Tests ====================


def test_v2_settings_crud():
    """Test complete CRUD cycle for settings."""
    # Set
    response = client.put("/v2/settings/user_name", json={"value": "John"})
    assert response.status_code == 200
    assert response.json()["value"] == "John"

    # Get
    response = client.get("/v2/settings/user_name")
    assert response.status_code == 200
    assert response.json()["value"] == "John"

    # List all
    client.put("/v2/settings/theme", json={"value": "dark"})
    response = client.get("/v2/settings")
    assert response.status_code == 200
    assert "user_name" in response.json()
    assert "theme" in response.json()

    # Update
    response = client.put("/v2/settings/user_name", json={"value": "Jane"})
    assert response.status_code == 200

    # Delete
    response = client.delete("/v2/settings/user_name")
    assert response.status_code == 204

    # Verify deletion
    response = client.get("/v2/settings/user_name")
    assert response.status_code == 404


def test_v2_settings_with_default():
    """Test getting setting with default value."""
    response = client.get("/v2/settings/nonexistent?default=default_value")
    assert response.status_code == 200
    assert response.json()["value"] == "default_value"


# ==================== Summary Test ====================


def test_v2_api_summary():
    """Summary test to verify all v2 endpoints are accessible."""
    endpoints = [
        ("GET", "/v2/conversations"),
        ("GET", "/v2/memories"),
        ("GET", "/v2/chat/sessions"),
        ("GET", "/v2/settings"),
    ]

    for method, path in endpoints:
        if method == "GET":
            response = client.get(path)
        assert response.status_code == 200, f"Failed: {method} {path}"

    print("\n✅ All V2 API endpoints are accessible and working!")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
