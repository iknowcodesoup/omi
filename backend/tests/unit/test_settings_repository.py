"""
Unit tests for SettingsRepository.

Following TDD methodology (RED → GREEN → REFACTOR):
1. Write failing tests first
2. Implement minimal code to make tests pass
3. Refactor if needed while keeping tests green
"""

import pytest
from sqlalchemy.orm import Session

from backend.database.repositories.settings_repository import SettingsRepository
from backend.database.sql_models.models import Setting


class TestSettingsRepository:
    """Test suite for SettingsRepository."""

    def test_get_setting_not_found(self, test_db: Session):
        """
        GIVEN a setting does not exist
        WHEN getting setting by key
        THEN return None
        """
        repo = SettingsRepository(test_db)
        result = repo.get_setting("nonexistent_key")
        assert result is None

    def test_set_setting_creates_new(self, test_db: Session):
        """
        GIVEN a setting does not exist
        WHEN setting a value
        THEN create new setting
        """
        repo = SettingsRepository(test_db)

        # Set a new setting
        setting = repo.set_setting("theme", "dark")

        # Verify
        assert setting is not None
        assert setting.key == "theme"
        assert setting.value == "dark"

        # Verify persisted (get_setting returns value string, not Setting object)
        fetched = repo.get_setting("theme")
        assert fetched is not None
        assert fetched == "dark"

    def test_set_setting_updates_existing(self, test_db: Session):
        """
        GIVEN a setting exists
        WHEN setting a new value
        THEN update the existing setting
        """
        # Setup: Create initial setting
        setting = Setting(key="theme", value="light")
        test_db.add(setting)
        test_db.commit()

        # Test: Update the setting
        repo = SettingsRepository(test_db)
        updated = repo.set_setting("theme", "dark")

        # Verify
        assert updated is not None
        assert updated.key == "theme"
        assert updated.value == "dark"

        # Verify only one setting exists with this key
        all_theme_settings = test_db.query(Setting).filter(Setting.key == "theme").all()
        assert len(all_theme_settings) == 1

    def test_delete_setting(self, test_db: Session):
        """
        GIVEN a setting exists
        WHEN deleting the setting
        THEN setting is removed
        """
        # Setup
        setting = Setting(key="theme", value="dark")
        test_db.add(setting)
        test_db.commit()

        # Test
        repo = SettingsRepository(test_db)
        result = repo.delete_setting("theme")

        # Verify
        assert result is True
        assert repo.get_setting("theme") is None

    def test_delete_setting_not_found(self, test_db: Session):
        """
        GIVEN a setting does not exist
        WHEN attempting to delete
        THEN return False
        """
        repo = SettingsRepository(test_db)
        result = repo.delete_setting("nonexistent_key")
        assert result is False

    def test_list_all_settings_empty(self, test_db: Session):
        """
        GIVEN no settings exist
        WHEN listing all settings
        THEN return empty dictionary
        """
        repo = SettingsRepository(test_db)
        settings = repo.list_all_settings()
        assert settings == {}

    def test_list_all_settings(self, test_db: Session):
        """
        GIVEN multiple settings exist
        WHEN listing all settings
        THEN return dictionary of all key-value pairs
        """
        # Setup: Create multiple settings
        settings_data = [
            Setting(key="theme", value="dark"),
            Setting(key="language", value="en"),
            Setting(key="notifications_enabled", value="true"),
        ]
        test_db.add_all(settings_data)
        test_db.commit()

        # Test
        repo = SettingsRepository(test_db)
        settings = repo.list_all_settings()

        # Verify
        assert len(settings) == 3
        assert settings["theme"] == "dark"
        assert settings["language"] == "en"
        assert settings["notifications_enabled"] == "true"

    def test_get_setting_returns_value_only(self, test_db: Session):
        """
        GIVEN a setting exists
        WHEN getting the setting
        THEN return the value string (not the Setting object)
        """
        # Setup
        setting = Setting(key="theme", value="dark")
        test_db.add(setting)
        test_db.commit()

        # Test
        repo = SettingsRepository(test_db)
        value = repo.get_setting("theme")

        # Verify - returns the value string, not the Setting object
        assert isinstance(value, str)
        assert value == "dark"

    def test_set_setting_with_complex_value(self, test_db: Session):
        """
        GIVEN a complex value (JSON-like string)
        WHEN setting the value
        THEN store as string
        """
        repo = SettingsRepository(test_db)

        # Set a JSON-like string value
        json_value = '{"color": "blue", "size": "large"}'
        setting = repo.set_setting("user_preferences", json_value)

        # Verify
        assert setting.value == json_value

        # Verify retrieval
        fetched = repo.get_setting("user_preferences")
        assert fetched == json_value

    def test_settings_are_global_not_user_scoped(self, test_db: Session):
        """
        GIVEN settings repository
        WHEN creating settings
        THEN settings are global (no user_id field)
        """
        repo = SettingsRepository(test_db)

        # Create setting
        setting = repo.set_setting("global_setting", "value")

        # Verify Setting model has no user_id attribute
        assert not hasattr(setting, 'user_id')

        # Verify in database
        db_setting = test_db.query(Setting).filter(Setting.key == "global_setting").first()
        assert db_setting is not None
        assert not hasattr(db_setting, 'user_id')
