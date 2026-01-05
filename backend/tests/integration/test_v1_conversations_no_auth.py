"""
Integration tests for V1 Conversations API without authentication.

Following TDD (Red-Green-Refactor) for Phase 2.1 of Single-User Transformation.
Tests that V1 endpoints work without authentication headers.
"""

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def test_client():
    """Create a test client for V1 API testing."""
    client = TestClient(app)
    yield client


def test_list_conversations_no_auth_header():
    """
    RED: Test that /v1/conversations works WITHOUT Authorization header.

    This test should FAIL initially because V1 endpoints require auth.
    After removing auth dependency, it should PASS.
    """
    client = TestClient(app)

    # Make request WITHOUT Authorization header
    response = client.get("/v1/conversations")

    # Should work without authentication in single-user mode
    assert response.status_code == 200, f"Expected 200, got {response.status_code}. Response: {response.json()}"
    assert isinstance(response.json(), list), "Response should be a list of conversations"


def test_get_conversation_by_id_no_auth():
    """
    RED: Test that /v1/conversations/{id} works without auth.

    This should FAIL initially due to auth requirement.
    """
    client = TestClient(app)

    # Try to get a conversation without auth header
    response = client.get("/v1/conversations/test-123")

    # Should return 404 (not found) rather than 401 (unauthorized)
    # A 401 means auth is still required
    assert response.status_code != 401, "Should not require authentication (got 401 Unauthorized)"


def test_create_conversation_no_auth():
    """
    RED: Test that POST /v1/conversations works without auth.

    This should FAIL initially due to auth requirement.
    """
    client = TestClient(app)

    # Try to create conversation without auth header
    response = client.post("/v1/conversations", json={})

    # Should NOT return 401 (unauthorized) or 403 (forbidden)
    assert response.status_code != 401, "Should not require authentication (got 401 Unauthorized)"
    assert response.status_code != 403, "Should not require authentication (got 403 Forbidden)"


def test_goals_endpoint_no_auth():
    """
    RED: Test that /v1/users/goals works without auth.

    Based on error logs showing: suggestGoal response: {"detail":"Authorization header not found"}
    """
    client = TestClient(app)

    # Try to access goals without auth
    response = client.get("/v1/users/goals")

    # Should NOT return 401
    assert response.status_code != 401, f"Should not require authentication. Got: {response.status_code} - {response.json()}"
