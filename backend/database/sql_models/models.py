"""
SQLAlchemy models for single-user Omi deployment.

These models replace the Firestore schema with a relational database schema.
All models are designed WITHOUT user_id fields, as the system assumes a single user.

Design Decisions:
- No user_id columns (single-user invariant)
- JSONB columns for flexible data (transcript_segments, structured_data)
- Text IDs for compatibility with existing UUID-based system
- Timestamps for all entities
- Foreign keys for relationships (e.g., messages -> chat_sessions)
"""

from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, LargeBinary, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Conversation(Base):
    """
    Conversation model for storing audio recording sessions and transcriptions.

    No user_id field - all conversations belong to the single user.
    """
    __tablename__ = 'conversations'

    id = Column(String, primary_key=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    transcript_segments = Column(JSON, default=list)  # JSONB in PostgreSQL
    processing_status = Column(String, nullable=True)  # pending, completed, failed
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    source = Column(String, nullable=True)  # e.g., "friend", "openglass"
    language = Column(String, nullable=True, default="en")

    # Structured data from processing
    structured = Column(JSON, nullable=True)

    # Audio metadata
    audio_url = Column(String, nullable=True)
    audio_file_path = Column(String, nullable=True)

    # Discarded status (soft delete)
    discarded = Column(JSON, default=False)

    # Geolocation
    geolocation = Column(JSON, nullable=True)

    # Photos
    photos = Column(JSON, default=list)

    # Apps data
    apps_response = Column(JSON, default=list)

    # Plugin processing
    plugins_response = Column(JSON, default=list)

    # External integration
    external_data = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Conversation(id={self.id}, created_at={self.created_at}, status={self.processing_status})>"


class Memory(Base):
    """
    Memory model for storing extracted insights and knowledge.

    No user_id field - all memories belong to the single user.
    """
    __tablename__ = 'memories'

    id = Column(String, primary_key=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    structured_data = Column(JSON, nullable=False)  # The actual memory content
    category = Column(String, nullable=True)  # fact, preference, experience, etc.

    # Source conversation
    conversation_id = Column(String, ForeignKey('conversations.id'), nullable=True)

    # Discarded status (soft delete)
    discarded = Column(JSON, default=False)

    # Visibility
    visibility = Column(String, nullable=True, default="private")

    # Embedding for vector search
    embedding_id = Column(String, nullable=True)  # Reference to vector DB

    # External integration
    external_data = Column(JSON, nullable=True)

    # Apps/plugins processing
    apps_response = Column(JSON, default=list)
    plugins_response = Column(JSON, default=list)

    def __repr__(self):
        return f"<Memory(id={self.id}, category={self.category}, created_at={self.created_at})>"


class Person(Base):
    """
    Person model for storing known contacts and speaker profiles.

    No user_id field - all people belong to the single user's context.
    """
    __tablename__ = 'people'

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)

    # Speaker diarization embedding
    speaker_embedding = Column(LargeBinary, nullable=True)

    # Additional metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship data
    relationship = Column(String, nullable=True)  # friend, colleague, family, etc.

    # Contact info
    contact_info = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Person(id={self.id}, name={self.name})>"


class ChatSession(Base):
    """
    Chat session model for grouping chat messages.

    No user_id field - all chat sessions belong to the single user.
    """
    __tablename__ = 'chat_sessions'

    id = Column(String, primary_key=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Session metadata
    title = Column(String, nullable=True)
    context = Column(JSON, nullable=True)  # Additional context for the session

    # Relationship to messages
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ChatSession(id={self.id}, created_at={self.created_at})>"


class Message(Base):
    """
    Message model for chat interactions.

    Messages belong to a chat session via foreign key.
    """
    __tablename__ = 'messages'

    id = Column(String, primary_key=True)
    session_id = Column(String, ForeignKey('chat_sessions.id'), nullable=False)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Message metadata (renamed from metadata to avoid SQLAlchemy reserved attribute)
    message_metadata = Column(JSON, nullable=True)

    # Relationship to session
    session = relationship("ChatSession", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, role={self.role}, session_id={self.session_id})>"


class Setting(Base):
    """
    Setting model for key-value configuration storage.

    Settings are global to the single user deployment.
    """
    __tablename__ = 'settings'

    key = Column(String, primary_key=True)
    value = Column(JSON, nullable=False)  # Flexible JSON value
    updated_at = Column(DateTime, nullable=True, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Setting(key={self.key})>"
