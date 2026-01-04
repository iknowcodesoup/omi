"""
V2 Chat API - Single-user, no authentication.

Simplified CRUD operations for chat sessions and messages using SQL repositories.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.sql_connection import get_db_session
from backend.database.repositories import ChatRepository
from backend.database.sql_models.models import ChatSession as ChatSessionModel, Message as MessageModel

# Pydantic models for request/response
from pydantic import BaseModel


class MessageCreate(BaseModel):
    """Request model for creating a message."""
    id: Optional[str] = None
    role: str  # user, assistant, system
    content: str
    message_metadata: Optional[dict] = None


class MessageResponse(BaseModel):
    """Response model for a message."""
    id: str
    session_id: str
    role: str
    content: str
    created_at: datetime
    message_metadata: Optional[dict] = None

    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    """Request model for creating a chat session."""
    id: Optional[str] = None
    title: Optional[str] = None
    context: Optional[dict] = None


class ChatSessionUpdate(BaseModel):
    """Request model for updating a chat session."""
    title: Optional[str] = None
    context: Optional[dict] = None


class ChatSessionResponse(BaseModel):
    """Response model for a chat session."""
    id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    title: Optional[str] = None
    context: Optional[dict] = None
    messages: Optional[List[MessageResponse]] = None

    class Config:
        from_attributes = True


router = APIRouter(prefix="/v2/chat", tags=["v2-chat"])


def _session_to_dict(session: ChatSessionModel, include_messages: bool = False) -> dict:
    """Convert SQLAlchemy model to dict."""
    result = {
        "id": session.id,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "title": session.title,
        "context": session.context,
    }

    if include_messages and session.messages:
        result["messages"] = [_message_to_dict(msg) for msg in session.messages]

    return result


def _message_to_dict(message: MessageModel) -> dict:
    """Convert SQLAlchemy message model to dict."""
    return {
        "id": message.id,
        "session_id": message.session_id,
        "role": message.role,
        "content": message.content,
        "created_at": message.created_at,
        "message_metadata": message.message_metadata,
    }


# ==================== Chat Session Endpoints ====================


@router.get("/sessions", response_model=List[ChatSessionResponse])
def list_chat_sessions(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db_session)
):
    """
    List all chat sessions (no user filtering).

    Args:
        limit: Maximum number of sessions to return
        offset: Number of sessions to skip
        db: Database session (injected)

    Returns:
        List of chat sessions ordered by updated_at descending
    """
    repo = ChatRepository(db)
    sessions = repo.list_sessions(limit=limit, offset=offset)
    return [_session_to_dict(session) for session in sessions]


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
def get_chat_session(
    session_id: str,
    include_messages: bool = Query(True, description="Include messages in response"),
    db: Session = Depends(get_db_session)
):
    """
    Get a specific chat session by ID.

    Args:
        session_id: The chat session ID
        include_messages: Whether to include messages in response
        db: Database session (injected)

    Returns:
        The chat session details with optional messages

    Raises:
        HTTPException 404: If session not found
    """
    repo = ChatRepository(db)
    session = repo.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    return _session_to_dict(session, include_messages=include_messages)


@router.post("/sessions", response_model=ChatSessionResponse, status_code=201)
def create_chat_session(
    data: ChatSessionCreate,
    db: Session = Depends(get_db_session)
):
    """
    Create a new chat session.

    Args:
        data: Chat session creation data
        db: Database session (injected)

    Returns:
        The created chat session
    """
    repo = ChatRepository(db)

    # Generate ID if not provided
    if not data.id:
        import uuid
        data.id = str(uuid.uuid4())

    # Prepare data for repository
    session_data = {
        "id": data.id,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "title": data.title,
        "context": data.context,
    }

    session = repo.create_session(session_data)
    return _session_to_dict(session)


@router.patch("/sessions/{session_id}", response_model=ChatSessionResponse)
def update_chat_session(
    session_id: str,
    data: ChatSessionUpdate,
    db: Session = Depends(get_db_session)
):
    """
    Update a chat session.

    Args:
        session_id: The chat session ID
        data: Fields to update
        db: Database session (injected)

    Returns:
        The updated chat session

    Raises:
        HTTPException 404: If session not found
    """
    repo = ChatRepository(db)

    # Only include fields that were actually provided
    updates = {k: v for k, v in data.dict(exclude_unset=True).items() if v is not None}

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    # Add updated_at timestamp
    updates["updated_at"] = datetime.utcnow()

    session = repo.update_session(session_id, updates)

    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    return _session_to_dict(session)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Delete a chat session and all its messages (cascade).

    Args:
        session_id: The chat session ID
        db: Database session (injected)

    Returns:
        No content (204)

    Raises:
        HTTPException 404: If session not found
    """
    repo = ChatRepository(db)
    success = repo.delete_session(session_id)

    if not success:
        raise HTTPException(status_code=404, detail="Chat session not found")

    return None


# ==================== Message Endpoints ====================


@router.get("/sessions/{session_id}/messages", response_model=List[MessageResponse])
def get_session_messages(
    session_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Get all messages for a chat session.

    Args:
        session_id: The chat session ID
        db: Database session (injected)

    Returns:
        List of messages ordered by created_at ascending
    """
    repo = ChatRepository(db)
    messages = repo.get_messages(session_id)
    return [_message_to_dict(msg) for msg in messages]


@router.post("/sessions/{session_id}/messages", response_model=MessageResponse, status_code=201)
def add_message_to_session(
    session_id: str,
    data: MessageCreate,
    db: Session = Depends(get_db_session)
):
    """
    Add a new message to a chat session.

    Args:
        session_id: The chat session ID
        data: Message creation data
        db: Database session (injected)

    Returns:
        The created message

    Raises:
        HTTPException 404: If session not found
    """
    repo = ChatRepository(db)

    # Verify session exists
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    # Generate ID if not provided
    if not data.id:
        import uuid
        data.id = str(uuid.uuid4())

    # Prepare data for repository
    message_data = {
        "id": data.id,
        "session_id": session_id,
        "role": data.role,
        "content": data.content,
        "created_at": datetime.utcnow(),
        "message_metadata": data.message_metadata,
    }

    message = repo.add_message(session_id, message_data)
    return _message_to_dict(message)


@router.delete("/messages/{message_id}", status_code=204)
def delete_message(
    message_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Delete a specific message.

    Note: This is a custom endpoint not available in ChatRepository.
    You would need to add this to the repository if needed.

    Args:
        message_id: The message ID
        db: Database session (injected)

    Returns:
        No content (204)

    Raises:
        HTTPException 404: If message not found
    """
    # This would require adding delete_message to ChatRepository
    # For now, return 501 Not Implemented
    raise HTTPException(
        status_code=501,
        detail="Message deletion not yet implemented. Delete the entire session instead."
    )
