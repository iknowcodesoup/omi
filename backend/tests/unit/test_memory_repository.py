"""
Unit tests for MemoryRepository.

Following TDD methodology (RED → GREEN → REFACTOR):
1. Write failing tests first
2. Implement minimal code to make tests pass
3. Refactor if needed while keeping tests green
"""

import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.repositories.memory_repository import MemoryRepository
from backend.database.sql_models.models import Memory


class TestMemoryRepository:
    """Test suite for MemoryRepository."""

    def test_list_memories_empty(self, test_db: Session):
        """
        GIVEN an empty database
        WHEN listing memories
        THEN return empty list
        """
        repo = MemoryRepository(test_db)
        memories = repo.list_memories()
        assert memories == []

    def test_list_memories_returns_all(self, test_db: Session):
        """
        GIVEN multiple memories in database
        WHEN listing memories
        THEN return ALL memories (no user filtering)
        """
        # Setup: Create test data
        mem1 = Memory(
            id="mem-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"title": "Memory 1"},
            category="fact"
        )
        mem2 = Memory(
            id="mem-2",
            created_at=datetime(2026, 1, 1, 11, 0, 0),
            structured_data={"title": "Memory 2"},
            category="event"
        )
        test_db.add_all([mem1, mem2])
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        memories = repo.list_memories()

        # Verify - memories are ordered by created_at DESC (newest first)
        assert len(memories) == 2
        assert memories[0].id == "mem-2"  # Created at 11:00 (newer)
        assert memories[1].id == "mem-1"  # Created at 10:00 (older)

    def test_get_memory_by_id(self, test_db: Session):
        """
        GIVEN a memory exists
        WHEN getting memory by ID
        THEN return the memory
        """
        # Setup
        memory = Memory(
            id="mem-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"title": "Test Memory"},
            category="fact"
        )
        test_db.add(memory)
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        result = repo.get_memory("mem-1")

        # Verify
        assert result is not None
        assert result.id == "mem-1"
        assert result.structured_data["title"] == "Test Memory"

    def test_get_memory_not_found(self, test_db: Session):
        """
        GIVEN a memory does not exist
        WHEN getting memory by ID
        THEN return None
        """
        repo = MemoryRepository(test_db)
        result = repo.get_memory("nonexistent")
        assert result is None

    def test_create_memory(self, test_db: Session):
        """
        GIVEN memory data
        WHEN creating memory
        THEN memory is persisted without user_id
        """
        repo = MemoryRepository(test_db)

        data = {
            "id": "mem-1",
            "created_at": datetime(2026, 1, 1, 12, 0, 0),
            "structured_data": {"title": "New Memory", "content": "Test content"},
            "category": "fact"
        }

        memory = repo.create_memory(data)

        # Verify returned memory
        assert memory.id == "mem-1"
        assert memory.category == "fact"
        assert memory.structured_data["title"] == "New Memory"

        # Verify persisted
        fetched = repo.get_memory("mem-1")
        assert fetched is not None
        assert fetched.id == "mem-1"

    def test_update_memory(self, test_db: Session):
        """
        GIVEN a memory exists
        WHEN updating memory fields
        THEN changes are persisted
        """
        # Setup
        memory = Memory(
            id="mem-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"title": "Original"},
            category="fact"
        )
        test_db.add(memory)
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        updates = {
            "structured_data": {"title": "Updated"},
            "category": "event"
        }
        updated = repo.update_memory("mem-1", updates)

        # Verify
        assert updated is not None
        assert updated.structured_data["title"] == "Updated"
        assert updated.category == "event"

        # Verify persisted
        fetched = repo.get_memory("mem-1")
        assert fetched.structured_data["title"] == "Updated"

    def test_update_memory_not_found(self, test_db: Session):
        """
        GIVEN a memory does not exist
        WHEN attempting to update
        THEN return None
        """
        repo = MemoryRepository(test_db)
        result = repo.update_memory("nonexistent", {"category": "event"})
        assert result is None

    def test_delete_memory(self, test_db: Session):
        """
        GIVEN a memory exists
        WHEN deleting memory
        THEN memory is removed
        """
        # Setup
        memory = Memory(
            id="mem-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"title": "To Delete"},
            category="fact"
        )
        test_db.add(memory)
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        result = repo.delete_memory("mem-1")

        # Verify
        assert result is True
        assert repo.get_memory("mem-1") is None

    def test_delete_memory_not_found(self, test_db: Session):
        """
        GIVEN a memory does not exist
        WHEN attempting to delete
        THEN return False
        """
        repo = MemoryRepository(test_db)
        result = repo.delete_memory("nonexistent")
        assert result is False

    def test_list_memories_ordered_by_created_at_desc(self, test_db: Session):
        """
        GIVEN multiple memories
        WHEN listing memories
        THEN return in descending order by created_at
        """
        # Setup - Create memories out of order
        mem1 = Memory(id="mem-1", created_at=datetime(2026, 1, 1, 10, 0, 0),
                     structured_data={}, category="fact")
        mem2 = Memory(id="mem-2", created_at=datetime(2026, 1, 1, 12, 0, 0),
                     structured_data={}, category="fact")
        mem3 = Memory(id="mem-3", created_at=datetime(2026, 1, 1, 11, 0, 0),
                     structured_data={}, category="fact")
        test_db.add_all([mem1, mem2, mem3])
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        memories = repo.list_memories()

        # Verify order (newest first)
        assert len(memories) == 3
        assert memories[0].id == "mem-2"  # 12:00
        assert memories[1].id == "mem-3"  # 11:00
        assert memories[2].id == "mem-1"  # 10:00

    def test_list_memories_with_limit(self, test_db: Session):
        """
        GIVEN multiple memories
        WHEN listing with limit parameter
        THEN return only limited number of memories
        """
        # Setup
        for i in range(5):
            memory = Memory(
                id=f"mem-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                structured_data={},
                category="fact"
            )
            test_db.add(memory)
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        memories = repo.list_memories(limit=2)

        # Verify
        assert len(memories) == 2

    def test_list_memories_with_offset(self, test_db: Session):
        """
        GIVEN multiple memories
        WHEN listing with offset parameter
        THEN skip specified number of memories
        """
        # Setup
        for i in range(5):
            memory = Memory(
                id=f"mem-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                structured_data={},
                category="fact"
            )
            test_db.add(memory)
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        memories = repo.list_memories(offset=2)

        # Verify
        assert len(memories) == 3
        # Should skip the 2 newest memories
        assert memories[0].id == "mem-2"  # Third newest

    def test_list_memories_filter_by_category(self, test_db: Session):
        """
        GIVEN memories with different categories
        WHEN listing with category filter
        THEN return only memories matching category
        """
        # Setup
        mem1 = Memory(id="mem-1", created_at=datetime(2026, 1, 1, 10, 0, 0),
                     structured_data={}, category="fact")
        mem2 = Memory(id="mem-2", created_at=datetime(2026, 1, 1, 11, 0, 0),
                     structured_data={}, category="event")
        mem3 = Memory(id="mem-3", created_at=datetime(2026, 1, 1, 12, 0, 0),
                     structured_data={}, category="fact")
        test_db.add_all([mem1, mem2, mem3])
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        memories = repo.list_memories(category="fact")

        # Verify
        assert len(memories) == 2
        assert all(m.category == "fact" for m in memories)
        assert memories[0].id == "mem-3"  # Newest fact
        assert memories[1].id == "mem-1"  # Older fact

    def test_search_memories(self, test_db: Session):
        """
        GIVEN memories with structured data
        WHEN searching with query string
        THEN return memories containing the query text
        """
        # Setup
        mem1 = Memory(
            id="mem-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"title": "Python programming", "content": "Learn Python"},
            category="fact"
        )
        mem2 = Memory(
            id="mem-2",
            created_at=datetime(2026, 1, 1, 11, 0, 0),
            structured_data={"title": "JavaScript basics", "content": "Learn JS"},
            category="fact"
        )
        test_db.add_all([mem1, mem2])
        test_db.commit()

        # Test
        repo = MemoryRepository(test_db)
        results = repo.search_memories("Python")

        # Verify
        assert len(results) == 1
        assert results[0].id == "mem-1"
