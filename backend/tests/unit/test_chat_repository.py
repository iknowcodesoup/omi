"""
Unit tests for ChatRepository.

Following TDD methodology (RED → GREEN → REFACTOR):
1. Write failing tests first
2. Implement minimal code to make tests pass
3. Refactor if needed while keeping tests green
"""

import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.repositories.chat_repository import ChatRepository
from backend.database.sql_models.models import ChatSession, Message


class TestChatRepository:
    """Test suite for ChatRepository."""

    def test_list_sessions_empty(self, test_db: Session):
        """
        GIVEN an empty database
        WHEN listing chat sessions
        THEN return empty list
        """
        repo = ChatRepository(test_db)
        sessions = repo.list_sessions()
        assert sessions == []

    def test_list_sessions_returns_all(self, test_db: Session):
        """
        GIVEN multiple chat sessions in database
        WHEN listing sessions
        THEN return ALL sessions (no user filtering)
        """
        # Setup: Create test data
        session1 = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="Chat 1"
        )
        session2 = ChatSession(
            id="session-2",
            created_at=datetime(2026, 1, 1, 11, 0, 0),
            title="Chat 2"
        )
        test_db.add_all([session1, session2])
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        sessions = repo.list_sessions()

        # Verify - sessions are ordered by created_at DESC (newest first)
        assert len(sessions) == 2
        assert sessions[0].id == "session-2"  # Created at 11:00 (newer)
        assert sessions[1].id == "session-1"  # Created at 10:00 (older)

    def test_get_session_by_id(self, test_db: Session):
        """
        GIVEN a chat session exists
        WHEN getting session by ID
        THEN return the session
        """
        # Setup
        session = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="Test Chat"
        )
        test_db.add(session)
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        result = repo.get_session("session-1")

        # Verify
        assert result is not None
        assert result.id == "session-1"
        assert result.title == "Test Chat"

    def test_get_session_not_found(self, test_db: Session):
        """
        GIVEN a session does not exist
        WHEN getting session by ID
        THEN return None
        """
        repo = ChatRepository(test_db)
        result = repo.get_session("nonexistent")
        assert result is None

    def test_create_session(self, test_db: Session):
        """
        GIVEN session data
        WHEN creating session
        THEN session is persisted without user_id
        """
        repo = ChatRepository(test_db)

        data = {
            "id": "session-1",
            "created_at": datetime(2026, 1, 1, 12, 0, 0),
            "title": "New Chat"
        }

        session = repo.create_session(data)

        # Verify returned session
        assert session.id == "session-1"
        assert session.title == "New Chat"

        # Verify persisted
        fetched = repo.get_session("session-1")
        assert fetched is not None
        assert fetched.id == "session-1"

    def test_delete_session(self, test_db: Session):
        """
        GIVEN a chat session exists
        WHEN deleting session
        THEN session and its messages are removed (cascade delete)
        """
        # Setup
        session = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="To Delete"
        )
        test_db.add(session)
        test_db.commit()

        # Add messages to the session
        message1 = Message(
            id="msg-1",
            session_id=session.id,
            role="user",
            content="Hello",
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )
        message2 = Message(
            id="msg-2",
            session_id=session.id,
            role="assistant",
            content="Hi!",
            created_at=datetime(2026, 1, 1, 10, 0, 5)
        )
        test_db.add_all([message1, message2])
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        result = repo.delete_session("session-1")

        # Verify
        assert result is True
        assert repo.get_session("session-1") is None
        # Verify messages were cascade deleted
        assert test_db.query(Message).filter(Message.session_id == "session-1").count() == 0

    def test_delete_session_not_found(self, test_db: Session):
        """
        GIVEN a session does not exist
        WHEN attempting to delete
        THEN return False
        """
        repo = ChatRepository(test_db)
        result = repo.delete_session("nonexistent")
        assert result is False

    def test_add_message(self, test_db: Session):
        """
        GIVEN a chat session exists
        WHEN adding a message to the session
        THEN message is persisted with correct session_id
        """
        # Setup: Create session
        session = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="Test Chat"
        )
        test_db.add(session)
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        message_data = {
            "id": "msg-1",
            "role": "user",
            "content": "Hello, world!",
            "created_at": datetime(2026, 1, 1, 10, 1, 0)
        }
        message = repo.add_message("session-1", message_data)

        # Verify
        assert message is not None
        assert message.id == "msg-1"
        assert message.session_id == "session-1"
        assert message.role == "user"
        assert message.content == "Hello, world!"

        # Verify persisted
        fetched_messages = test_db.query(Message).filter(Message.session_id == "session-1").all()
        assert len(fetched_messages) == 1
        assert fetched_messages[0].id == "msg-1"

    def test_add_message_session_not_found(self, test_db: Session):
        """
        GIVEN a session does not exist
        WHEN attempting to add a message
        THEN return None
        """
        repo = ChatRepository(test_db)
        message_data = {
            "id": "msg-1",
            "role": "user",
            "content": "Hello"
        }
        result = repo.add_message("nonexistent-session", message_data)
        assert result is None

    def test_get_messages(self, test_db: Session):
        """
        GIVEN a session with multiple messages
        WHEN getting messages for the session
        THEN return all messages ordered by created_at ASC (oldest first)
        """
        # Setup: Create session
        session = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="Test Chat"
        )
        test_db.add(session)
        test_db.commit()

        # Add messages
        msg1 = Message(
            id="msg-1",
            session_id=session.id,
            role="user",
            content="Hello",
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )
        msg2 = Message(
            id="msg-2",
            session_id=session.id,
            role="assistant",
            content="Hi there!",
            created_at=datetime(2026, 1, 1, 10, 0, 5)
        )
        msg3 = Message(
            id="msg-3",
            session_id=session.id,
            role="user",
            content="How are you?",
            created_at=datetime(2026, 1, 1, 10, 0, 10)
        )
        test_db.add_all([msg1, msg2, msg3])
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        messages = repo.get_messages("session-1")

        # Verify - ordered by created_at ASC (conversation order)
        assert len(messages) == 3
        assert messages[0].id == "msg-1"  # First message
        assert messages[1].id == "msg-2"  # Second message
        assert messages[2].id == "msg-3"  # Third message

    def test_get_messages_empty_session(self, test_db: Session):
        """
        GIVEN a session with no messages
        WHEN getting messages
        THEN return empty list
        """
        # Setup: Create session without messages
        session = ChatSession(
            id="session-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            title="Empty Chat"
        )
        test_db.add(session)
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        messages = repo.get_messages("session-1")

        # Verify
        assert messages == []

    def test_list_sessions_with_limit(self, test_db: Session):
        """
        GIVEN multiple chat sessions
        WHEN listing with limit parameter
        THEN return only limited number of sessions
        """
        # Setup
        for i in range(5):
            session = ChatSession(
                id=f"session-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                title=f"Chat {i}"
            )
            test_db.add(session)
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        sessions = repo.list_sessions(limit=2)

        # Verify
        assert len(sessions) == 2

    def test_list_sessions_with_offset(self, test_db: Session):
        """
        GIVEN multiple chat sessions
        WHEN listing with offset parameter
        THEN skip specified number of sessions
        """
        # Setup
        for i in range(5):
            session = ChatSession(
                id=f"session-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0),
                title=f"Chat {i}"
            )
            test_db.add(session)
        test_db.commit()

        # Test
        repo = ChatRepository(test_db)
        sessions = repo.list_sessions(offset=2)

        # Verify
        assert len(sessions) == 3
        # Should skip the 2 newest sessions
        assert sessions[0].id == "session-2"  # Third newest
