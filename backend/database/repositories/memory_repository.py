"""
MemoryRepository for single-user Omi backend.

Provides data access methods for Memory entities without user_id filtering.
All operations assume single-user context.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.database.sql_models.models import Memory


class MemoryRepository:
    """Repository for managing Memory entities in single-user context."""

    def __init__(self, session: Session):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy session for database operations
        """
        self.session = session

    def list_memories(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        category: Optional[str] = None
    ) -> List[Memory]:
        """
        List all memories in descending order by created_at.

        Args:
            limit: Maximum number of memories to return
            offset: Number of memories to skip
            category: Filter by memory category (e.g., 'fact', 'event')

        Returns:
            List of Memory objects ordered by created_at DESC (newest first)
        """
        query = self.session.query(Memory).order_by(Memory.created_at.desc())

        if category:
            query = query.filter(Memory.category == category)

        if offset is not None:
            query = query.offset(offset)

        if limit is not None:
            query = query.limit(limit)

        return query.all()

    def get_memory(self, memory_id: str) -> Optional[Memory]:
        """
        Get a memory by ID.

        Args:
            memory_id: The memory ID

        Returns:
            Memory object if found, None otherwise
        """
        return self.session.query(Memory).filter(
            Memory.id == memory_id
        ).first()

    def create_memory(self, data: Dict[str, Any]) -> Memory:
        """
        Create a new memory.

        Args:
            data: Dictionary containing memory fields (id, created_at, structured_data, category, etc.)

        Returns:
            Created Memory object
        """
        memory = Memory(**data)
        self.session.add(memory)
        self.session.commit()
        self.session.refresh(memory)
        return memory

    def update_memory(
        self,
        memory_id: str,
        updates: Dict[str, Any]
    ) -> Optional[Memory]:
        """
        Update a memory's fields.

        Args:
            memory_id: The memory ID
            updates: Dictionary of fields to update

        Returns:
            Updated Memory object if found, None otherwise
        """
        memory = self.get_memory(memory_id)
        if not memory:
            return None

        for key, value in updates.items():
            if hasattr(memory, key):
                setattr(memory, key, value)

        self.session.commit()
        self.session.refresh(memory)
        return memory

    def delete_memory(self, memory_id: str) -> bool:
        """
        Delete a memory by ID.

        Args:
            memory_id: The memory ID

        Returns:
            True if deleted, False if not found
        """
        memory = self.get_memory(memory_id)
        if not memory:
            return False

        self.session.delete(memory)
        self.session.commit()
        return True

    def search_memories(
        self,
        query: str,
        limit: Optional[int] = None
    ) -> List[Memory]:
        """
        Search memories by query string in structured_data.

        Note: This is a basic implementation using Python-level filtering.
        For production, consider implementing database-level full-text search
        using SQLite FTS5 or PostgreSQL pg_trgm.

        Args:
            query: Search query string
            limit: Maximum number of results to return

        Returns:
            List of Memory objects containing the query text
        """
        search_query = self.session.query(Memory).order_by(Memory.created_at.desc())

        if limit is not None:
            # Get more results for filtering
            search_query = search_query.limit(limit * 10)

        results = []
        for memory in search_query.all():
            if memory.structured_data:
                # Case-insensitive search in structured_data JSON
                if query.lower() in str(memory.structured_data).lower():
                    results.append(memory)
                    if limit and len(results) >= limit:
                        break

        return results
