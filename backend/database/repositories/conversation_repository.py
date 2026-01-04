"""
ConversationRepository for single-user Omi deployment.

Provides CRUD operations for conversations WITHOUT user_id scoping.
All conversations belong to the single user.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime

from backend.database.sql_models.models import Conversation


class ConversationRepository:
    """
    Repository for managing conversation data.

    All operations assume single-user deployment (no user_id filtering).
    """

    def __init__(self, session: Session):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy session for database operations
        """
        self.session = session

    def list_conversations(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[Conversation]:
        """
        List all conversations ordered by created_at DESC (newest first).

        Args:
            limit: Maximum number of conversations to return
            offset: Number of conversations to skip

        Returns:
            List of Conversation objects

        Example:
            repo = ConversationRepository(session)
            conversations = repo.list_conversations(limit=10, offset=0)
        """
        query = self.session.query(Conversation).order_by(Conversation.created_at.desc())

        if offset is not None:
            query = query.offset(offset)

        if limit is not None:
            query = query.limit(limit)

        return query.all()

    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """
        Get a conversation by ID.

        Args:
            conversation_id: The conversation ID

        Returns:
            Conversation object if found, None otherwise

        Example:
            repo = ConversationRepository(session)
            conversation = repo.get_conversation("conv-123")
        """
        return self.session.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()

    def create_conversation(self, data: Dict[str, Any]) -> Conversation:
        """
        Create a new conversation.

        Args:
            data: Dictionary containing conversation fields

        Returns:
            Created Conversation object

        Example:
            repo = ConversationRepository(session)
            conversation = repo.create_conversation({
                "id": "conv-123",
                "created_at": datetime.utcnow(),
                "processing_status": "pending"
            })
        """
        conversation = Conversation(**data)
        self.session.add(conversation)
        self.session.commit()
        self.session.refresh(conversation)
        return conversation

    def update_conversation(
        self,
        conversation_id: str,
        updates: Dict[str, Any]
    ) -> Optional[Conversation]:
        """
        Update a conversation's fields.

        Args:
            conversation_id: The conversation ID
            updates: Dictionary of fields to update

        Returns:
            Updated Conversation object if found, None otherwise

        Example:
            repo = ConversationRepository(session)
            conversation = repo.update_conversation(
                "conv-123",
                {"processing_status": "completed"}
            )
        """
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return None

        for key, value in updates.items():
            if hasattr(conversation, key):
                setattr(conversation, key, value)

        self.session.commit()
        self.session.refresh(conversation)
        return conversation

    def delete_conversation(self, conversation_id: str) -> bool:
        """
        Delete a conversation.

        Args:
            conversation_id: The conversation ID

        Returns:
            True if deleted, False if not found

        Example:
            repo = ConversationRepository(session)
            success = repo.delete_conversation("conv-123")
        """
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return False

        self.session.delete(conversation)
        self.session.commit()
        return True

    def count_conversations(self) -> int:
        """
        Count total number of conversations.

        Returns:
            Total conversation count

        Example:
            repo = ConversationRepository(session)
            total = repo.count_conversations()
        """
        return self.session.query(Conversation).count()

    def search_conversations(
        self,
        query: str,
        limit: Optional[int] = None
    ) -> List[Conversation]:
        """
        Search conversations by text content in transcript_segments.

        Note: This is a basic implementation. For production, consider
        full-text search indexes or external search service.

        Args:
            query: Search query text
            limit: Maximum number of results

        Returns:
            List of matching Conversation objects

        Example:
            repo = ConversationRepository(session)
            results = repo.search_conversations("meeting notes", limit=10)
        """
        # Basic JSON search - will work on both SQLite and PostgreSQL
        # For production, consider FTS5 (SQLite) or pg_trgm (PostgreSQL)
        search_query = self.session.query(Conversation).filter(
            Conversation.transcript_segments.isnot(None)
        ).order_by(Conversation.created_at.desc())

        if limit is not None:
            search_query = search_query.limit(limit)

        # Filter results in Python (basic implementation)
        # TODO: Implement database-level full-text search
        results = []
        for conv in search_query.all():
            if conv.transcript_segments:
                for segment in conv.transcript_segments:
                    if isinstance(segment, dict) and 'text' in segment:
                        if query.lower() in segment['text'].lower():
                            results.append(conv)
                            break

        return results
