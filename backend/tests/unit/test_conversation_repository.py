"""
Unit tests for ConversationRepository.

Following TDD: Tests written BEFORE implementation.
Tests verify single-user behavior (no user_id filtering).
"""

import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from backend.database.repositories.conversation_repository import ConversationRepository
from backend.database.sql_models.models import Conversation


class TestConversationRepository:
    """Test ConversationRepository CRUD operations without user_id scoping."""

    def test_list_conversations_empty(self, test_db: Session):
        """
        GIVEN an empty database
        WHEN listing conversations
        THEN return empty list
        """
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()
        assert conversations == []

    def test_list_conversations_returns_all(self, test_db: Session):
        """
        GIVEN multiple conversations in database
        WHEN listing conversations
        THEN return ALL conversations (no user filtering)
        """
        # Setup: Create test data
        conv1 = Conversation(
            id="conv-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            processing_status="completed"
        )
        conv2 = Conversation(
            id="conv-2",
            created_at=datetime(2026, 1, 1, 11, 0, 0),
            processing_status="pending"
        )
        test_db.add_all([conv1, conv2])
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()

        # Verify - conversations are ordered by created_at DESC (newest first)
        assert len(conversations) == 2
        assert conversations[0].id == "conv-2"  # Created at 11:00 (newer)
        assert conversations[1].id == "conv-1"  # Created at 10:00 (older)

    def test_get_conversation_by_id(self, test_db: Session):
        """
        GIVEN a conversation exists
        WHEN getting by ID
        THEN return the conversation
        """
        # Setup
        conv = Conversation(
            id="conv-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            processing_status="completed"
        )
        test_db.add(conv)
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        result = repo.get_conversation("conv-1")

        # Verify
        assert result is not None
        assert result.id == "conv-1"
        assert result.processing_status == "completed"

    def test_get_conversation_not_found(self, test_db: Session):
        """
        GIVEN conversation does not exist
        WHEN getting by ID
        THEN return None
        """
        repo = ConversationRepository(test_db)
        result = repo.get_conversation("nonexistent")
        assert result is None

    def test_create_conversation(self, test_db: Session):
        """
        GIVEN conversation data
        WHEN creating conversation
        THEN conversation is persisted without user_id
        """
        repo = ConversationRepository(test_db)

        data = {
            "id": "conv-1",
            "created_at": datetime(2026, 1, 1, 10, 0, 0),
            "transcript_segments": [{"text": "Hello"}],
            "processing_status": "pending"
        }

        conversation = repo.create_conversation(data)

        # Verify returned object
        assert conversation.id == "conv-1"
        assert conversation.processing_status == "pending"
        assert len(conversation.transcript_segments) == 1

        # Verify persisted in database
        fetched = repo.get_conversation("conv-1")
        assert fetched is not None
        assert fetched.id == "conv-1"

    def test_update_conversation(self, test_db: Session):
        """
        GIVEN a conversation exists
        WHEN updating its fields
        THEN changes are persisted
        """
        # Setup
        conv = Conversation(
            id="conv-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            processing_status="pending"
        )
        test_db.add(conv)
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        updates = {
            "processing_status": "completed",
            "transcript_segments": [{"text": "Updated transcript"}]
        }
        updated = repo.update_conversation("conv-1", updates)

        # Verify
        assert updated is not None
        assert updated.processing_status == "completed"
        assert len(updated.transcript_segments) == 1

        # Verify persisted
        fetched = repo.get_conversation("conv-1")
        assert fetched.processing_status == "completed"

    def test_update_conversation_not_found(self, test_db: Session):
        """
        GIVEN conversation does not exist
        WHEN updating
        THEN return None
        """
        repo = ConversationRepository(test_db)
        result = repo.update_conversation("nonexistent", {"processing_status": "completed"})
        assert result is None

    def test_delete_conversation(self, test_db: Session):
        """
        GIVEN a conversation exists
        WHEN deleting
        THEN conversation is removed from database
        """
        # Setup
        conv = Conversation(
            id="conv-1",
            created_at=datetime(2026, 1, 1, 10, 0, 0)
        )
        test_db.add(conv)
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        result = repo.delete_conversation("conv-1")

        # Verify
        assert result is True

        # Verify deleted
        fetched = repo.get_conversation("conv-1")
        assert fetched is None

    def test_delete_conversation_not_found(self, test_db: Session):
        """
        GIVEN conversation does not exist
        WHEN deleting
        THEN return False
        """
        repo = ConversationRepository(test_db)
        result = repo.delete_conversation("nonexistent")
        assert result is False

    def test_list_conversations_ordered_by_created_at_desc(self, test_db: Session):
        """
        GIVEN multiple conversations
        WHEN listing
        THEN conversations are ordered by created_at DESC (newest first)
        """
        # Setup: Create conversations in non-chronological order
        conv1 = Conversation(id="conv-1", created_at=datetime(2026, 1, 1, 10, 0, 0))
        conv2 = Conversation(id="conv-2", created_at=datetime(2026, 1, 1, 12, 0, 0))
        conv3 = Conversation(id="conv-3", created_at=datetime(2026, 1, 1, 11, 0, 0))
        test_db.add_all([conv1, conv2, conv3])
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()

        # Verify: Newest first
        assert len(conversations) == 3
        assert conversations[0].id == "conv-2"  # 12:00 (newest)
        assert conversations[1].id == "conv-3"  # 11:00
        assert conversations[2].id == "conv-1"  # 10:00 (oldest)

    def test_list_conversations_with_limit(self, test_db: Session):
        """
        GIVEN 5 conversations
        WHEN listing with limit=2
        THEN return only 2 conversations
        """
        # Setup
        for i in range(5):
            conv = Conversation(
                id=f"conv-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0)
            )
            test_db.add(conv)
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations(limit=2)

        # Verify
        assert len(conversations) == 2

    def test_list_conversations_with_offset(self, test_db: Session):
        """
        GIVEN 5 conversations
        WHEN listing with offset=2
        THEN skip first 2 conversations
        """
        # Setup
        for i in range(5):
            conv = Conversation(
                id=f"conv-{i}",
                created_at=datetime(2026, 1, 1, 10 + i, 0, 0)
            )
            test_db.add(conv)
        test_db.commit()

        # Test
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations(offset=2)

        # Verify: Should get 3 conversations (total 5 - offset 2)
        assert len(conversations) == 3
        # Newest first, so offset=2 skips conv-4 and conv-3
        assert conversations[0].id == "conv-2"
