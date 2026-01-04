"""
PersonRepository for single-user Omi backend.

Provides data access methods for Person entities without user_id filtering.
All operations assume single-user context.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.database.sql_models.models import Person


class PersonRepository:
    """Repository for managing Person entities in single-user context."""

    def __init__(self, session: Session):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy session for database operations
        """
        self.session = session

    def list_people(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[Person]:
        """
        List all people in descending order by created_at.

        Args:
            limit: Maximum number of people to return
            offset: Number of people to skip

        Returns:
            List of Person objects ordered by created_at DESC (newest first)
        """
        query = self.session.query(Person).order_by(Person.created_at.desc())

        if offset is not None:
            query = query.offset(offset)

        if limit is not None:
            query = query.limit(limit)

        return query.all()

    def get_person(self, person_id: str) -> Optional[Person]:
        """
        Get a person by ID.

        Args:
            person_id: The person ID

        Returns:
            Person object if found, None otherwise
        """
        return self.session.query(Person).filter(
            Person.id == person_id
        ).first()

    def create_person(self, data: Dict[str, Any]) -> Person:
        """
        Create a new person.

        Args:
            data: Dictionary containing person fields (id, name, created_at, relationship, etc.)

        Returns:
            Created Person object
        """
        person = Person(**data)
        self.session.add(person)
        self.session.commit()
        self.session.refresh(person)
        return person

    def update_person(
        self,
        person_id: str,
        updates: Dict[str, Any]
    ) -> Optional[Person]:
        """
        Update a person's fields.

        Args:
            person_id: The person ID
            updates: Dictionary of fields to update

        Returns:
            Updated Person object if found, None otherwise
        """
        person = self.get_person(person_id)
        if not person:
            return None

        for key, value in updates.items():
            if hasattr(person, key):
                setattr(person, key, value)

        self.session.commit()
        self.session.refresh(person)
        return person

    def delete_person(self, person_id: str) -> bool:
        """
        Delete a person by ID.

        Args:
            person_id: The person ID

        Returns:
            True if deleted, False if not found
        """
        person = self.get_person(person_id)
        if not person:
            return False

        self.session.delete(person)
        self.session.commit()
        return True
