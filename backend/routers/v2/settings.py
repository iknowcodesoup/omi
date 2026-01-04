"""
V2 Settings API - Single-user, no authentication.

Simple key-value store for application settings using SQL repositories.
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.database.sql_connection import get_db_session
from backend.database.repositories import SettingsRepository

# Pydantic models for request/response
from pydantic import BaseModel


class SettingResponse(BaseModel):
    """Response model for a setting."""
    key: str
    value: Any
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class SettingUpdate(BaseModel):
    """Request model for updating a setting value."""
    value: Any


router = APIRouter(prefix="/v2/settings", tags=["v2-settings"])


@router.get("", response_model=Dict[str, Any])
def list_all_settings(
    db: Session = Depends(get_db_session)
):
    """
    Get all settings as a dictionary.

    Args:
        db: Database session (injected)

    Returns:
        Dictionary of all settings (key -> value)
    """
    repo = SettingsRepository(db)
    return repo.get_all_settings()


@router.get("/{key}")
def get_setting(
    key: str,
    default: Optional[str] = None,
    db: Session = Depends(get_db_session)
):
    """
    Get a specific setting by key.

    Args:
        key: The setting key
        default: Default value if key not found
        db: Database session (injected)

    Returns:
        The setting value or default

    Raises:
        HTTPException 404: If setting not found and no default provided
    """
    repo = SettingsRepository(db)
    value = repo.get_setting(key, default=default)

    if value is None and default is None:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")

    return {"key": key, "value": value}


@router.put("/{key}", response_model=SettingResponse)
def set_setting(
    key: str,
    data: SettingUpdate,
    db: Session = Depends(get_db_session)
):
    """
    Set or update a setting value.

    Args:
        key: The setting key
        data: The setting value to set
        db: Database session (injected)

    Returns:
        The updated setting
    """
    repo = SettingsRepository(db)
    repo.set_setting(key, data.value)

    return {"key": key, "value": data.value}


@router.delete("/{key}", status_code=204)
def delete_setting(
    key: str,
    db: Session = Depends(get_db_session)
):
    """
    Delete a setting.

    Args:
        key: The setting key
        db: Database session (injected)

    Returns:
        No content (204)

    Raises:
        HTTPException 404: If setting not found
    """
    repo = SettingsRepository(db)
    success = repo.delete_setting(key)

    if not success:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")

    return None
