"""
Integration tests for V2 Settings API.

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


def test_list_settings_empty(test_client):
    """Test listing settings when database is empty."""
    response = test_client.get("/v2/settings")
    assert response.status_code == 200
    assert response.json() == {}


def test_set_setting(test_client):
    """Test setting a new setting."""
    setting_data = {"value": "John Doe"}

    response = test_client.put("/v2/settings/user_name", json=setting_data)
    assert response.status_code == 200

    data = response.json()
    assert data["key"] == "user_name"
    assert data["value"] == "John Doe"


def test_get_setting(test_client):
    """Test getting a specific setting."""
    response = test_client.get("/v2/settings/user_name")
    assert response.status_code == 200

    data = response.json()
    assert data["key"] == "user_name"
    assert data["value"] == "John Doe"


def test_get_setting_with_default(test_client):
    """Test getting a non-existent setting with default value."""
    response = test_client.get("/v2/settings/nonexistent?default=default_value")
    assert response.status_code == 200

    data = response.json()
    assert data["value"] == "default_value"


def test_get_setting_not_found(test_client):
    """Test getting a non-existent setting without default."""
    response = test_client.get("/v2/settings/nonexistent")
    assert response.status_code == 404


def test_set_multiple_settings(test_client):
    """Test setting multiple settings."""
    settings = {
        "theme": "dark",
        "language": "en",
        "notifications": True
    }

    for key, value in settings.items():
        response = test_client.put(f"/v2/settings/{key}", json={"value": value})
        assert response.status_code == 200


def test_list_all_settings(test_client):
    """Test listing all settings."""
    response = test_client.get("/v2/settings")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, dict)
    assert "user_name" in data
    assert "theme" in data
    assert "language" in data
    assert data["user_name"] == "John Doe"
    assert data["theme"] == "dark"


def test_update_setting(test_client):
    """Test updating an existing setting."""
    update_data = {"value": "Jane Smith"}

    response = test_client.put("/v2/settings/user_name", json=update_data)
    assert response.status_code == 200

    # Verify update
    get_response = test_client.get("/v2/settings/user_name")
    assert get_response.json()["value"] == "Jane Smith"


def test_delete_setting(test_client):
    """Test deleting a setting."""
    response = test_client.delete("/v2/settings/user_name")
    assert response.status_code == 204

    # Verify deletion
    get_response = test_client.get("/v2/settings/user_name")
    assert get_response.status_code == 404


def test_delete_nonexistent_setting(test_client):
    """Test deleting a non-existent setting."""
    response = test_client.delete("/v2/settings/nonexistent")
    assert response.status_code == 404


def test_no_authentication_required(test_client):
    """Test that no authentication header is required."""
    setting_data = {"value": "test_value"}

    response = test_client.put("/v2/settings/test_key", json=setting_data)
    assert response.status_code == 200

    # Clean up
    test_client.delete("/v2/settings/test_key")
