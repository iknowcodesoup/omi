"""
SettingsRepository for single-user Omi backend.

Provides data access methods for Setting entities (key-value store).
All settings are global (no user_id scoping).
"""

from typing import Optional, Dict
from sqlalchemy.orm import Session

from backend.database.sql_models.models import Setting


class SettingsRepository:
    """Repository for managing Setting entities in single-user context."""

    def __init__(self, session: Session):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy session for database operations
        """
        self.session = session

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get a setting value by key.

        Args:
            key: The setting key
            default: Default value to return if key not found

        Returns:
            Setting value as string if found, default value (or None) otherwise
        """
        setting = self.session.query(Setting).filter(
            Setting.key == key
        ).first()

        return setting.value if setting else default

    def set_setting(self, key: str, value: str) -> Setting:
        """
        Set a setting value.

        If the setting exists, update it. Otherwise, create a new setting.

        Args:
            key: The setting key
            value: The setting value (stored as string)

        Returns:
            The Setting object (created or updated)
        """
        setting = self.session.query(Setting).filter(
            Setting.key == key
        ).first()

        if setting:
            # Update existing setting
            setting.value = value
        else:
            # Create new setting
            setting = Setting(key=key, value=value)
            self.session.add(setting)

        self.session.commit()
        self.session.refresh(setting)
        return setting

    def delete_setting(self, key: str) -> bool:
        """
        Delete a setting by key.

        Args:
            key: The setting key

        Returns:
            True if deleted, False if not found
        """
        setting = self.session.query(Setting).filter(
            Setting.key == key
        ).first()

        if not setting:
            return False

        self.session.delete(setting)
        self.session.commit()
        return True

    def list_all_settings(self) -> Dict[str, str]:
        """
        Get all settings as a dictionary.

        Returns:
            Dictionary mapping setting keys to values
        """
        settings = self.session.query(Setting).all()
        return {setting.key: setting.value for setting in settings}
