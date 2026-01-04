"""
V2 Memories API - Single-user, no authentication.

Simplified CRUD operations using SQL repositories.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.sql_connection import get_db_session
from backend.database.repositories import MemoryRepository
from backend.database.sql_models.models import Memory as MemoryModel

# Pydantic models for request/response
from pydantic import BaseModel


class MemoryCreate(BaseModel):
    """Request model for creating a memory."""
    id: Optional[str] = None
    structured_data: dict
    category: Optional[str] = None
    conversation_id: Optional[str] = None
    visibility: Optional[str] = "private"
    embedding_id: Optional[str] = None
    external_data: Optional[dict] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None


class MemoryUpdate(BaseModel):
    """Request model for updating a memory."""
    structured_data: Optional[dict] = None
    category: Optional[str] = None
    conversation_id: Optional[str] = None
    discarded: Optional[bool] = None
    visibility: Optional[str] = None
    embedding_id: Optional[str] = None
    external_data: Optional[dict] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None


class MemoryResponse(BaseModel):
    """Response model for a memory."""
    id: str
    created_at: datetime
    structured_data: dict
    category: Optional[str] = None
    conversation_id: Optional[str] = None
    discarded: Optional[bool] = None
    visibility: Optional[str] = None
    embedding_id: Optional[str] = None
    external_data: Optional[dict] = None
    apps_response: Optional[List[dict]] = None
    plugins_response: Optional[List[dict]] = None

    class Config:
        from_attributes = True


router = APIRouter(prefix="/v2/memories", tags=["v2-memories"])


def _memory_to_dict(memory: MemoryModel) -> dict:
    """Convert SQLAlchemy model to dict."""
    return {
        "id": memory.id,
        "created_at": memory.created_at,
        "structured_data": memory.structured_data,
        "category": memory.category,
        "conversation_id": memory.conversation_id,
        "discarded": memory.discarded,
        "visibility": memory.visibility,
        "embedding_id": memory.embedding_id,
        "external_data": memory.external_data,
        "apps_response": memory.apps_response or [],
        "plugins_response": memory.plugins_response or [],
    }


@router.get("", response_model=List[MemoryResponse])
def list_memories(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    category: Optional[str] = Query(None, description="Filter by category"),
    db: Session = Depends(get_db_session)
):
    """
    List all memories (no user filtering).

    Args:
        limit: Maximum number of memories to return
        offset: Number of memories to skip
        category: Optional category filter
        db: Database session (injected)

    Returns:
        List of memories ordered by created_at descending
    """
    repo = MemoryRepository(db)
    memories = repo.list_memories(limit=limit, offset=offset, category=category)
    return [_memory_to_dict(mem) for mem in memories]


@router.get("/{memory_id}", response_model=MemoryResponse)
def get_memory(
    memory_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Get a specific memory by ID.

    Args:
        memory_id: The memory ID
        db: Database session (injected)

    Returns:
        The memory details

    Raises:
        HTTPException 404: If memory not found
    """
    repo = MemoryRepository(db)
    memory = repo.get_memory(memory_id)

    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    return _memory_to_dict(memory)


@router.post("", response_model=MemoryResponse, status_code=201)
def create_memory(
    data: MemoryCreate,
    db: Session = Depends(get_db_session)
):
    """
    Create a new memory.

    Args:
        data: Memory creation data
        db: Database session (injected)

    Returns:
        The created memory
    """
    repo = MemoryRepository(db)

    # Generate ID if not provided
    if not data.id:
        import uuid
        data.id = str(uuid.uuid4())

    # Prepare data for repository
    memory_data = {
        "id": data.id,
        "created_at": datetime.utcnow(),
        "structured_data": data.structured_data,
        "category": data.category,
        "conversation_id": data.conversation_id,
        "visibility": data.visibility or "private",
        "embedding_id": data.embedding_id,
        "external_data": data.external_data,
        "apps_response": data.apps_response or [],
        "plugins_response": data.plugins_response or [],
    }

    memory = repo.create_memory(memory_data)
    return _memory_to_dict(memory)


@router.patch("/{memory_id}", response_model=MemoryResponse)
def update_memory(
    memory_id: str,
    data: MemoryUpdate,
    db: Session = Depends(get_db_session)
):
    """
    Update a memory.

    Args:
        memory_id: The memory ID
        data: Fields to update
        db: Database session (injected)

    Returns:
        The updated memory

    Raises:
        HTTPException 404: If memory not found
    """
    repo = MemoryRepository(db)

    # Only include fields that were actually provided
    updates = {k: v for k, v in data.dict(exclude_unset=True).items() if v is not None}

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    memory = repo.update_memory(memory_id, updates)

    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    return _memory_to_dict(memory)


@router.delete("/{memory_id}", status_code=204)
def delete_memory(
    memory_id: str,
    db: Session = Depends(get_db_session)
):
    """
    Delete a memory.

    Args:
        memory_id: The memory ID
        db: Database session (injected)

    Returns:
        No content (204)

    Raises:
        HTTPException 404: If memory not found
    """
    repo = MemoryRepository(db)
    success = repo.delete_memory(memory_id)

    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")

    return None


@router.get("/search/{query}", response_model=List[MemoryResponse])
def search_memories(
    query: str,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db_session)
):
    """
    Search memories by query text.

    Note: This uses basic Python-level filtering on structured_data.
    For production, consider implementing FTS5 (SQLite) or pg_trgm (PostgreSQL).

    Args:
        query: Search query text
        limit: Maximum number of results
        db: Database session (injected)

    Returns:
        List of matching memories
    """
    repo = MemoryRepository(db)
    memories = repo.search_memories(query, limit=limit)
    return [_memory_to_dict(mem) for mem in memories]
