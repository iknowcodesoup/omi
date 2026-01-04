"""
ChatRepository for single-user Omi backend.

Provides data access methods for ChatSession and Message entities without user_id filtering.
All operations assume single-user context.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.database.sql_models.models import ChatSession, Message


class ChatRepository:
    """Repository for managing ChatSession and Message entities in single-user context."""

    def __init__(self, session: Session):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy session for database operations
        """
        self.session = session

    def list_sessions(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[ChatSession]:
        """
        List all chat sessions in descending order by created_at.

        Args:
            limit: Maximum number of sessions to return
            offset: Number of sessions to skip

        Returns:
            List of ChatSession objects ordered by created_at DESC (newest first)
        """
        query = self.session.query(ChatSession).order_by(ChatSession.created_at.desc())

        if offset is not None:
            query = query.offset(offset)

        if limit is not None:
            query = query.limit(limit)

        return query.all()

    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """
        Get a chat session by ID.

        Args:
            session_id: The chat session ID

        Returns:
            ChatSession object if found, None otherwise
        """
        return self.session.query(ChatSession).filter(
            ChatSession.id == session_id
        ).first()

    def create_session(self, data: Dict[str, Any]) -> ChatSession:
        """
        Create a new chat session.

        Args:
            data: Dictionary containing session fields (id, created_at, title, etc.)

        Returns:
            Created ChatSession object
        """
        chat_session = ChatSession(**data)
        self.session.add(chat_session)
        self.session.commit()
        self.session.refresh(chat_session)
        return chat_session

    def update_session(
        self,
        session_id: str,
        updates: Dict[str, Any]
    ) -> Optional[ChatSession]:
        """
        Update a chat session's fields.

        Args:
            session_id: The chat session ID
            updates: Dictionary of fields to update

        Returns:
            Updated ChatSession object if found, None otherwise
        """
        chat_session = self.get_session(session_id)
        if not chat_session:
            return None

        for key, value in updates.items():
            if hasattr(chat_session, key):
                setattr(chat_session, key, value)

        self.session.commit()
        self.session.refresh(chat_session)
        return chat_session

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a chat session by ID.

        Note: This will cascade delete all messages in the session due to the
        cascade="all, delete-orphan" relationship configuration.

        Args:
            session_id: The chat session ID

        Returns:
            True if deleted, False if not found
        """
        chat_session = self.get_session(session_id)
        if not chat_session:
            return False

        self.session.delete(chat_session)
        self.session.commit()
        return True

    def add_message(
        self,
        session_id: str,
        message_data: Dict[str, Any]
    ) -> Optional[Message]:
        """
        Add a message to a chat session.

        Args:
            session_id: The chat session ID
            message_data: Dictionary containing message fields (id, role, content, created_at, etc.)

        Returns:
            Created Message object if session exists, None otherwise
        """
        # Verify session exists
        chat_session = self.get_session(session_id)
        if not chat_session:
            return None

        # Add session_id to message data
        message_data["session_id"] = session_id
        message = Message(**message_data)
        self.session.add(message)
        self.session.commit()
        self.session.refresh(message)
        return message

    def get_messages(self, session_id: str) -> List[Message]:
        """
        Get all messages for a chat session.

        Args:
            session_id: The chat session ID

        Returns:
            List of Message objects ordered by created_at ASC (conversation order)
        """
        return self.session.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.created_at.asc()).all()
