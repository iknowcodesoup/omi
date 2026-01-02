"""
Test database models for single-user transformation.

Following TDD workflow (Red-Green-Refactor):
1. RED: Write failing test
2. GREEN: Write minimal code to pass
3. REFACTOR: Clean up while keeping tests green
"""

import pytest
from datetime import datetime


class TestConversationModel:
    """Test Conversation SQLAlchemy model without user_id field."""

    def test_conversation_model_creation(self):
        """
        GIVEN conversation data without user_id
        WHEN creating a Conversation model instance
        THEN the conversation should be created successfully
        """
        from backend.database.sql_models.models import Conversation

        conversation = Conversation(
            id="test-123",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            transcript_segments=[],
            processing_status="pending"
        )

        assert conversation.id == "test-123"
        assert conversation.created_at == datetime(2026, 1, 1, 10, 0, 0)
        assert conversation.transcript_segments == []
        assert conversation.processing_status == "pending"
        # Verify no user_id field exists
        assert not hasattr(conversation, 'user_id')

    def test_conversation_model_has_required_fields(self):
        """
        GIVEN Conversation model class
        WHEN inspecting its fields
        THEN it should have all required fields without user_id
        """
        from backend.database.sql_models.models import Conversation

        # Check required columns exist
        assert hasattr(Conversation, 'id')
        assert hasattr(Conversation, 'created_at')
        assert hasattr(Conversation, 'transcript_segments')
        assert hasattr(Conversation, 'processing_status')

        # Verify no user_id column
        assert not hasattr(Conversation, 'user_id')


class TestMemoryModel:
    """Test Memory SQLAlchemy model without user_id field."""

    def test_memory_model_creation(self):
        """
        GIVEN memory data without user_id
        WHEN creating a Memory model instance
        THEN the memory should be created successfully
        """
        from backend.database.sql_models.models import Memory

        memory = Memory(
            id="mem-123",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            structured_data={"key": "value"},
            category="fact"
        )

        assert memory.id == "mem-123"
        assert memory.created_at == datetime(2026, 1, 1, 10, 0, 0)
        assert memory.structured_data == {"key": "value"}
        assert memory.category == "fact"
        # Verify no user_id field exists
        assert not hasattr(memory, 'user_id')


class TestPersonModel:
    """Test Person SQLAlchemy model without user_id field."""

    def test_person_model_creation(self):
        """
        GIVEN person data without user_id
        WHEN creating a Person model instance
        THEN the person should be created successfully
        """
        from backend.database.sql_models.models import Person

        person = Person(
            id="person-123",
            name="John Doe",
            speaker_embedding=b"binary_data"
        )

        assert person.id == "person-123"
        assert person.name == "John Doe"
        assert person.speaker_embedding == b"binary_data"
        # Verify no user_id field exists
        assert not hasattr(person, 'user_id')


class TestChatSessionModel:
    """Test ChatSession SQLAlchemy model without user_id field."""

    def test_chat_session_model_creation(self):
        """
        GIVEN chat session data without user_id
        WHEN creating a ChatSession model instance
        THEN the chat session should be created successfully
        """
        from backend.database.sql_models.models import ChatSession

        session = ChatSession(
            id="session-123",
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )

        assert session.id == "session-123"
        assert session.created_at == datetime(2026, 1, 1, 10, 0, 0)
        # Verify no user_id field exists
        assert not hasattr(session, 'user_id')


class TestMessageModel:
    """Test Message SQLAlchemy model."""

    def test_message_model_creation(self):
        """
        GIVEN message data with session_id foreign key
        WHEN creating a Message model instance
        THEN the message should be created successfully
        """
        from backend.database.sql_models.models import Message

        message = Message(
            id="msg-123",
            session_id="session-123",
            role="user",
            content="Hello, how are you?",
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )

        assert message.id == "msg-123"
        assert message.session_id == "session-123"
        assert message.role == "user"
        assert message.content == "Hello, how are you?"
        assert message.created_at == datetime(2026, 1, 1, 10, 0, 0)


class TestSettingModel:
    """Test Setting SQLAlchemy model for key-value configuration."""

    def test_setting_model_creation(self):
        """
        GIVEN setting data
        WHEN creating a Setting model instance
        THEN the setting should be created successfully
        """
        from backend.database.sql_models.models import Setting

        setting = Setting(
            key="language",
            value={"preference": "English"}
        )

        assert setting.key == "language"
        assert setting.value == {"preference": "English"}
