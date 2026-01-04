"""
Pytest configuration and fixtures for single-user Omi backend tests.

Provides test database sessions, test clients, and sample data fixtures.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
# from fastapi.testclient import TestClient  # Will be uncommented when API tests are written
from datetime import datetime

from backend.database.sql_models.models import Base, Conversation, Memory, Person, ChatSession, Message, Setting
from backend.database.sql_connection import get_db_session
# from backend.main import app  # Will be imported when API tests are written


@pytest.fixture
def test_db() -> Session:
    """
    Create an in-memory SQLite database for testing.

    Each test gets a fresh database with all tables created.
    Database is automatically cleaned up after the test.

    Usage:
        def test_something(test_db):
            # test_db is a Session instance
            conversation = Conversation(id="test-1", created_at=datetime.utcnow())
            test_db.add(conversation)
            test_db.commit()
    """
    # Create in-memory SQLite engine
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False}
    )

    # Create all tables
    Base.metadata.create_all(engine)

    # Create session factory
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Create session
    session = TestSessionLocal()

    yield session

    # Cleanup
    session.close()
    engine.dispose()


@pytest.fixture
def client(test_db):
    """
    Create a FastAPI test client with test database dependency override.

    Usage:
        def test_api_endpoint(client):
            response = client.get("/v1/conversations")
            assert response.status_code == 200
    """
    # This will be implemented when we integrate with FastAPI
    # For now, tests will use repositories directly
    pass


@pytest.fixture
def sample_conversation(test_db) -> Conversation:
    """
    Create a sample conversation for testing.

    Returns:
        Conversation: A conversation with id="test-conv-1"
    """
    conversation = Conversation(
        id="test-conv-1",
        created_at=datetime(2026, 1, 1, 10, 0, 0),
        transcript_segments=[
            {
                "text": "Hello world",
                "speaker": "SPEAKER_0",
                "start": 0.0,
                "end": 1.5
            }
        ],
        processing_status="completed",
        language="en"
    )
    test_db.add(conversation)
    test_db.commit()
    test_db.refresh(conversation)
    return conversation


@pytest.fixture
def sample_memory(test_db) -> Memory:
    """
    Create a sample memory for testing.

    Returns:
        Memory: A memory with id="test-mem-1"
    """
    memory = Memory(
        id="test-mem-1",
        created_at=datetime(2026, 1, 1, 12, 0, 0),
        structured_data={
            "title": "Test Memory",
            "description": "This is a test memory"
        },
        category="fact"
    )
    test_db.add(memory)
    test_db.commit()
    test_db.refresh(memory)
    return memory


@pytest.fixture
def sample_person(test_db) -> Person:
    """
    Create a sample person for testing.

    Returns:
        Person: A person with id="test-person-1"
    """
    person = Person(
        id="test-person-1",
        name="John Doe",
        created_at=datetime(2026, 1, 1, 9, 0, 0),
        relationship="friend"
    )
    test_db.add(person)
    test_db.commit()
    test_db.refresh(person)
    return person


@pytest.fixture
def sample_chat_session(test_db) -> ChatSession:
    """
    Create a sample chat session with messages for testing.

    Returns:
        ChatSession: A chat session with id="test-session-1" and 2 messages
    """
    session = ChatSession(
        id="test-session-1",
        created_at=datetime(2026, 1, 1, 14, 0, 0),
        title="Test Chat"
    )
    test_db.add(session)
    test_db.commit()

    # Add messages
    message1 = Message(
        id="test-msg-1",
        session_id=session.id,
        role="user",
        content="Hello",
        created_at=datetime(2026, 1, 1, 14, 0, 0)
    )
    message2 = Message(
        id="test-msg-2",
        session_id=session.id,
        role="assistant",
        content="Hi there!",
        created_at=datetime(2026, 1, 1, 14, 0, 10)
    )
    test_db.add_all([message1, message2])
    test_db.commit()
    test_db.refresh(session)
    return session
