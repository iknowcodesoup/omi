"""
Unit tests for PersonRepository.

Following TDD methodology (RED → GREEN → REFACTOR):
1. Write failing tests first
2. Implement minimal code to make tests pass
3. Refactor if needed while keeping tests green
"""

import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.repositories.person_repository import PersonRepository
from backend.database.sql_models.models import Person


class TestPersonRepository:
    """Test suite for PersonRepository."""

    def test_list_people_empty(self, test_db: Session):
        """
        GIVEN an empty database
        WHEN listing people
        THEN return empty list
        """
        repo = PersonRepository(test_db)
        people = repo.list_people()
        assert people == []

    def test_list_people_returns_all(self, test_db: Session):
        """
        GIVEN multiple people in database
        WHEN listing people
        THEN return ALL people (no user filtering)
        """
        # Setup: Create test data
        person1 = Person(
            id="person-1",
            name="Alice",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            relationship="friend"
        )
        person2 = Person(
            id="person-2",
            name="Bob",
            created_at=datetime(2026, 1, 1, 11, 0, 0),
            relationship="colleague"
        )
        test_db.add_all([person1, person2])
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        people = repo.list_people()

        # Verify - people are ordered by created_at DESC (newest first)
        assert len(people) == 2
        assert people[0].id == "person-2"  # Created at 11:00 (newer)
        assert people[1].id == "person-1"  # Created at 10:00 (older)

    def test_get_person_by_id(self, test_db: Session):
        """
        GIVEN a person exists
        WHEN getting person by ID
        THEN return the person
        """
        # Setup
        person = Person(
            id="person-1",
            name="Alice",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            relationship="friend"
        )
        test_db.add(person)
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        result = repo.get_person("person-1")

        # Verify
        assert result is not None
        assert result.id == "person-1"
        assert result.name == "Alice"

    def test_get_person_not_found(self, test_db: Session):
        """
        GIVEN a person does not exist
        WHEN getting person by ID
        THEN return None
        """
        repo = PersonRepository(test_db)
        result = repo.get_person("nonexistent")
        assert result is None

    def test_create_person(self, test_db: Session):
        """
        GIVEN person data
        WHEN creating person
        THEN person is persisted without user_id
        """
        repo = PersonRepository(test_db)

        data = {
            "id": "person-1",
            "name": "Alice",
            "created_at": datetime(2026, 1, 1, 12, 0, 0),
            "relationship": "friend"
        }

        person = repo.create_person(data)

        # Verify returned person
        assert person.id == "person-1"
        assert person.name == "Alice"
        assert person.relationship == "friend"

        # Verify persisted
        fetched = repo.get_person("person-1")
        assert fetched is not None
        assert fetched.id == "person-1"

    def test_update_person(self, test_db: Session):
        """
        GIVEN a person exists
        WHEN updating person fields
        THEN changes are persisted
        """
        # Setup
        person = Person(
            id="person-1",
            name="Alice",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            relationship="friend"
        )
        test_db.add(person)
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        updates = {
            "name": "Alice Smith",
            "relationship": "best friend"
        }
        updated = repo.update_person("person-1", updates)

        # Verify
        assert updated is not None
        assert updated.name == "Alice Smith"
        assert updated.relationship == "best friend"

        # Verify persisted
        fetched = repo.get_person("person-1")
        assert fetched.name == "Alice Smith"

    def test_update_person_not_found(self, test_db: Session):
        """
        GIVEN a person does not exist
        WHEN attempting to update
        THEN return None
        """
        repo = PersonRepository(test_db)
        result = repo.update_person("nonexistent", {"name": "Nobody"})
        assert result is None

    def test_delete_person(self, test_db: Session):
        """
        GIVEN a person exists
        WHEN deleting person
        THEN person is removed
        """
        # Setup
        person = Person(
            id="person-1",
            name="Alice",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            relationship="friend"
        )
        test_db.add(person)
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        result = repo.delete_person("person-1")

        # Verify
        assert result is True
        assert repo.get_person("person-1") is None

    def test_delete_person_not_found(self, test_db: Session):
        """
        GIVEN a person does not exist
        WHEN attempting to delete
        THEN return False
        """
        repo = PersonRepository(test_db)
        result = repo.delete_person("nonexistent")
        assert result is False

    def test_list_people_ordered_by_created_at_desc(self, test_db: Session):
        """
        GIVEN multiple people
        WHEN listing people
        THEN return in descending order by created_at
        """
        # Setup - Create people out of order
        person1 = Person(id="person-1", name="Alice",
                        created_at=datetime(2026, 1, 1, 10, 0, 0), relationship="friend")
        person2 = Person(id="person-2", name="Bob",
                        created_at=datetime(2026, 1, 1, 12, 0, 0), relationship="friend")
        person3 = Person(id="person-3", name="Charlie",
                        created_at=datetime(2026, 1, 1, 11, 0, 0), relationship="friend")
        test_db.add_all([person1, person2, person3])
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        people = repo.list_people()

        # Verify order (newest first)
        assert len(people) == 3
        assert people[0].id == "person-2"  # 12:00
        assert people[1].id == "person-3"  # 11:00
        assert people[2].id == "person-1"  # 10:00

    def test_list_people_with_limit(self, test_db: Session):
        """
        GIVEN multiple people
        WHEN listing with limit parameter
        THEN return only limited number of people
        """
        # Setup
        for i in range(5):
            person = Person(
                id=f"person-{i}",
                name=f"Person {i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                relationship="friend"
            )
            test_db.add(person)
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        people = repo.list_people(limit=2)

        # Verify
        assert len(people) == 2

    def test_list_people_with_offset(self, test_db: Session):
        """
        GIVEN multiple people
        WHEN listing with offset parameter
        THEN skip specified number of people
        """
        # Setup
        for i in range(5):
            person = Person(
                id=f"person-{i}",
                name=f"Person {i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                relationship="friend"
            )
            test_db.add(person)
        test_db.commit()

        # Test
        repo = PersonRepository(test_db)
        people = repo.list_people(offset=2)

        # Verify
        assert len(people) == 3
        # Should skip the 2 newest people
        assert people[0].id == "person-2"  # Third newest
