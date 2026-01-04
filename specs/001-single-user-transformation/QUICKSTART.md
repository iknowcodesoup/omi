# Quick Start: Single-User Transformation Implementation

This guide helps you continue implementing the single-user transformation from where it was left off.

---

## Current Status

✅ **Completed**: Database models, SQL connection, ConversationRepository with tests
⏳ **Next**: Implement remaining repositories (Memory, Person, Chat, Settings)

---

## Setup Development Environment

### 1. Install Testing Dependencies

```bash
cd backend
pip install -r requirements-dev.txt
```

This installs:
- pytest (testing framework)
- pytest-cov (coverage reporting)
- pytest-asyncio (async test support)
- pytest-mock (mocking utilities)

### 2. Verify Setup

```bash
# Test that imports work
python -c "from backend.database.sql_models.models import Conversation; print('Models loaded successfully')"

# Test that database connection works
python -c "from backend.database.sql_connection import get_database_engine; engine = get_database_engine(database_type='sqlite', database_path=':memory:'); print('Database connection OK')"
```

---

## TDD Workflow (Red → Green → Refactor)

For each repository, follow this exact pattern:

### Example: Creating MemoryRepository

#### Step 1: RED (Write Failing Tests)

Create `backend/tests/unit/test_memory_repository.py`:

```python
import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.repositories.memory_repository import MemoryRepository
from backend.database.sql_models.models import Memory


class TestMemoryRepository:
    def test_list_memories_empty(self, test_db: Session):
        """GIVEN an empty database
        WHEN listing memories
        THEN return empty list"""
        repo = MemoryRepository(test_db)
        memories = repo.list_memories()
        assert memories == []

    def test_create_memory(self, test_db: Session):
        """GIVEN memory data
        WHEN creating memory
        THEN memory is persisted without user_id"""
        repo = MemoryRepository(test_db)

        data = {
            "id": "mem-1",
            "created_at": datetime(2026, 1, 1, 12, 0, 0),
            "structured_data": {"title": "Test Memory"},
            "category": "fact"
        }

        memory = repo.create_memory(data)

        assert memory.id == "mem-1"
        assert memory.category == "fact"

        # Verify persisted
        fetched = repo.get_memory("mem-1")
        assert fetched is not None

    # Add more tests following TEST.md scenarios
```

#### Step 2: Run Tests (Expect Failure)

```bash
pytest backend/tests/unit/test_memory_repository.py -v
```

Expected output:
```
FAILED - ModuleNotFoundError: No module named 'backend.database.repositories.memory_repository'
```

This is CORRECT (RED phase).

#### Step 3: GREEN (Minimal Implementation)

Create `backend/database/repositories/memory_repository.py`:

```python
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.database.sql_models.models import Memory


class MemoryRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_memories(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        category: Optional[str] = None
    ) -> List[Memory]:
        query = self.session.query(Memory).order_by(Memory.created_at.desc())

        if category:
            query = query.filter(Memory.category == category)

        if offset is not None:
            query = query.offset(offset)

        if limit is not None:
            query = query.limit(limit)

        return query.all()

    def get_memory(self, memory_id: str) -> Optional[Memory]:
        return self.session.query(Memory).filter(
            Memory.id == memory_id
        ).first()

    def create_memory(self, data: Dict[str, Any]) -> Memory:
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
        # Basic implementation - filter in Python
        # TODO: Implement database-level full-text search
        search_query = self.session.query(Memory).order_by(Memory.created_at.desc())

        if limit is not None:
            search_query = search_query.limit(limit * 2)  # Get more for filtering

        results = []
        for memory in search_query.all():
            if memory.structured_data:
                # Search in structured_data JSON
                if query.lower() in str(memory.structured_data).lower():
                    results.append(memory)
                    if limit and len(results) >= limit:
                        break

        return results
```

#### Step 4: Run Tests Again (Expect Success)

```bash
pytest backend/tests/unit/test_memory_repository.py -v
```

Expected output:
```
test_list_memories_empty PASSED
test_create_memory PASSED
...
```

All tests GREEN ✅

#### Step 5: REFACTOR (Optional)

Improve code quality while keeping tests green:
- Add type hints
- Add docstrings
- Optimize queries
- Add error handling

Run tests after each change to ensure they stay green.

#### Step 6: Update __init__.py

Add to `backend/database/repositories/__init__.py`:

```python
from backend.database.repositories.memory_repository import MemoryRepository

__all__ = [
    "ConversationRepository",
    "MemoryRepository",
]
```

---

## Repeat for Each Repository

1. **MemoryRepository** (above example)
2. **PersonRepository** - Similar pattern for Person model
3. **ChatRepository** - Handles ChatSession + Message models
4. **SettingsRepository** - Key-value store operations

---

## Running Tests

### Run All Unit Tests

```bash
pytest backend/tests/unit/ -v
```

### Run Specific Test File

```bash
pytest backend/tests/unit/test_conversation_repository.py -v
```

### Run with Coverage

```bash
pytest backend/tests/unit/ --cov=backend.database.repositories --cov-report=html
```

View coverage report:
```bash
# Open backend/htmlcov/index.html in browser
```

### Run Specific Test

```bash
pytest backend/tests/unit/test_conversation_repository.py::TestConversationRepository::test_list_conversations_empty -v
```

---

## Commit Strategy

After each GREEN test, commit:

```bash
# RED commit
git add backend/tests/unit/test_memory_repository.py
git commit -m "test: add failing tests for MemoryRepository"

# GREEN commit
git add backend/database/repositories/memory_repository.py
git commit -m "feat: implement MemoryRepository (minimal)"

# REFACTOR commit (if applicable)
git add backend/database/repositories/memory_repository.py
git commit -m "refactor: add docstrings and type hints to MemoryRepository"
```

---

## Test Checklist Per Repository

For each repository, ensure tests cover:

- [ ] `list_*()` with empty database
- [ ] `list_*()` returns all items (no user filtering)
- [ ] `list_*()` with limit parameter
- [ ] `list_*()` with offset parameter
- [ ] `get_*()` by ID (found)
- [ ] `get_*()` by ID (not found)
- [ ] `create_*()` persists data
- [ ] `update_*()` modifies fields
- [ ] `update_*()` with nonexistent ID
- [ ] `delete_*()` removes item
- [ ] `delete_*()` with nonexistent ID
- [ ] Any custom methods (e.g., `search_*()`, `count_*()`)

---

## Common Issues & Solutions

### Issue: Tests fail with "No module named 'backend'"

**Solution**: Ensure you're running pytest from the `backend/` directory:
```bash
cd backend
pytest tests/unit/ -v
```

### Issue: Import errors for models

**Solution**: Check that `__init__.py` files exist in:
- `backend/database/sql_models/__init__.py`
- `backend/database/repositories/__init__.py`

### Issue: SQLite3 errors

**Solution**: Ensure SQLite3 is installed:
```bash
python -c "import sqlite3; print(sqlite3.sqlite_version)"
```

### Issue: Tests pass individually but fail together

**Solution**: Ensure test isolation - each test should create its own data:
```python
def test_something(test_db):
    # Don't rely on data from other tests
    # Create your own test data
    conv = Conversation(id="test-1", ...)
    test_db.add(conv)
    test_db.commit()
```

---

## Next Phase Checklist

After completing all repositories:

- [ ] All repository tests pass
- [ ] Code coverage ≥ 80%
- [ ] All repositories follow same pattern
- [ ] No user_id fields anywhere
- [ ] All tests deterministic (no random data)
- [ ] Update [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)
- [ ] Move to Phase 2: Backend API Layer

---

## Questions?

Refer to:
- [DESIGN.md](DESIGN.md) - Architecture and contracts
- [PLAN.md](PLAN.md) - TDD workflow details
- [TEST.md](TEST.md) - Test scenarios and requirements
- [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) - Current progress

---

## Quick Reference: File Locations

```
backend/
├── database/
│   ├── sql_models/
│   │   └── models.py                 # SQLAlchemy models (DONE)
│   ├── repositories/
│   │   ├── __init__.py              # Repository exports
│   │   ├── conversation_repository.py  # DONE ✅
│   │   ├── memory_repository.py     # TODO
│   │   ├── person_repository.py     # TODO
│   │   ├── chat_repository.py       # TODO
│   │   └── settings_repository.py   # TODO
│   └── sql_connection.py            # Database connection (DONE)
├── tests/
│   ├── conftest.py                  # Test fixtures (DONE)
│   ├── unit/
│   │   ├── test_conversation_repository.py  # DONE ✅
│   │   ├── test_memory_repository.py     # TODO
│   │   ├── test_person_repository.py     # TODO
│   │   ├── test_chat_repository.py       # TODO
│   │   └── test_settings_repository.py   # TODO
│   └── integration/
│       └── (future API tests)
└── requirements-dev.txt             # Testing dependencies (DONE)
```
