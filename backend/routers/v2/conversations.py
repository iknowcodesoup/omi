"""
V2 Conversations API - Single-user, no authentication.

Simplified CRUD operations using SQL repositories.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.sql_connection import get_db_session
from backend.database.repositories import ConversationRepository
from backend.database.sql_models.models import Conversation as ConversationModel

# Pydantic models for request/response
from pydantic import BaseModel


class ConversationCreate(BaseModel):
    """Request model for creating a conversation."""
    id: Optional[str] = None
    transcript_segments: Optional[List[dict]] = None
    processing_status: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    source: Optional[str] = None
    language: Optional[str] = "en"
    structured: Optional[dict] = None
    audio_url: Optional[str] = None
    audio_file_path: Optional[str] = None
    geolocation: Optional[dict] = None
    photos: Optional[List[dict]] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None
    external_data: Optional[dict] = None


class ConversationUpdate(BaseModel):
    """Request model for updating a conversation."""
    transcript_segments: Optional[List[dict]] = None
    processing_status: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    source: Optional[str] = None
    language: Optional[str] = None
    structured: Optional[dict] = None
    audio_url: Optional[str] = None
    audio_file_path: Optional[str] = None
    discarded: Optional[bool] = None
    geolocation: Optional[dict] = None
    photos: Optional[List[dict]] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None
    external_data: Optional[dict] = None


class ConversationResponse(BaseModel):
    """Response model for a conversation."""
    id: str
    created_at: datetime
    transcript_segments: Optional[List[dict]] = None
    processing_status: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    source: Optional[str] = None
    language: Optional[str] = None
    structured: Optional[dict] = None
    audio_url: Optional[str] = None
    audio_file_path: Optional[str] = None
    discarded: Optional[bool] = None
    geolocation: Optional[dict] = None
    photos: Optional[List[dict]] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None
    external_data: Optional[dict] = None

    class Config:
        from_attributes = True


router = APIRouter(prefix="/v2/conversations", tags=["v2-conversations"])


def _conversation_to_dict(conversation: ConversationModel) -> dict:
    """Convert SQLAlchemy model to dict."""
    return {
        "id": conversation.id,
        "created_at": conversation.created_at,
        "transcript_segments": conversation.transcript_segments or [],
        "processing_status": conversation.processing_status,
        "started_at": conversation.started_at,
        "finished_at": conversation.finished_at,
        "source": conversation.source,
        "language": conversation.language,
        "structured": conversation.structured,
        "audio_url": conversation.audio_url,
        "audio_file_path": conversation.audio_file_path,
        "discarded": conversation.discarded,
        "geolocation": conversation.geolocation,
        "photos": conversation.photos or [],
        "apps_response": conversation.apps_response or [],
        "plugins_response": conversation.plugins_response or [],
        "external_data": conversation.external_data,
    }


@router.get("", response_model=List[ConversationResponse])
def list_conversations(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db_session)
):
    """
    List all conversations (no user filtering).

    Args:
        limit: Maximum number of conversations to return
        offset: Number of conversations to skip
        db: Database session (injected)

    Returns:
        List of conversations ordered by created_at descending
    """
    repo = ConversationRepository(db)
    conversations = repo.list_conversations(limit=limit, offset=offset)
    return [_conversation_to_dict(conv) for conv in conversations]


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Get a specific conversation by ID.

    Args:
        conversation_id: The conversation ID
        db: Database session (injected)

    Returns:
        The conversation details

    Raises:
        HTTPException 404: If conversation not found
    """
    repo = ConversationRepository(db)
    conversation = repo.get_conversation(conversation_id)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return _conversation_to_dict(conversation)


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation(
    data: ConversationCreate,
    db: Session = Depends(get_db_session)
):
    """
    Create a new conversation.

    Args:
        data: Conversation creation data
        db: Database session (injected)

    Returns:
        The created conversation
    """
    repo = ConversationRepository(db)

    # Generate ID if not provided
    if not data.id:
        import uuid
        data.id = str(uuid.uuid4())

    # Prepare data for repository
    conversation_data = {
        "id": data.id,
        "created_at": datetime.utcnow(),
        "transcript_segments": data.transcript_segments or [],
        "processing_status": data.processing_status,
        "started_at": data.started_at,
        "finished_at": data.finished_at,
        "source": data.source,
        "language": data.language or "en",
        "structured": data.structured,
        "audio_url": data.audio_url,
        "audio_file_path": data.audio_file_path,
        "geolocation": data.geolocation,
        "photos": data.photos or [],
        "apps_response": data.apps_response or [],
        "plugins_response": data.plugins_response or [],
        "external_data": data.external_data,
    }

    conversation = repo.create_conversation(conversation_data)
    return _conversation_to_dict(conversation)


@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(
    conversation_id: str,
    data: ConversationUpdate,
    db: Session = Depends(get_db_session)
):
    """
    Update a conversation.

    Args:
        conversation_id: The conversation ID
        data: Fields to update
        db: Database session (injected)

    Returns:
        The updated conversation

    Raises:
        HTTPException 404: If conversation not found
    """
    repo = ConversationRepository(db)

    # Only include fields that were actually provided
    updates = {k: v for k, v in data.dict(exclude_unset=True).items() if v is not None}

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    conversation = repo.update_conversation(conversation_id, updates)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return _conversation_to_dict(conversation)


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Delete a conversation.

    Args:
        conversation_id: The conversation ID
        db: Database session (injected)

    Returns:
        No content (204)

    Raises:
        HTTPException 404: If conversation not found
    """
    repo = ConversationRepository(db)
    success = repo.delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return None


@router.get("/search/{query}", response_model=List[ConversationResponse])
def search_conversations(
    query: str,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db_session)
):
    """
    Search conversations by query text.

    Note: This uses basic Python-level filtering. For production,
    consider implementing FTS5 (SQLite) or pg_trgm (PostgreSQL).

    Args:
        query: Search query text
        limit: Maximum number of results
        db: Database session (injected)

    Returns:
        List of matching conversations
    """
    repo = ConversationRepository(db)
    conversations = repo.search_conversations(query, limit=limit)
    return [_conversation_to_dict(conv) for conv in conversations]
