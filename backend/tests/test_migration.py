"""
Migration Tests for Firestore to SQL Migration Tools

Tests the export and import tools to ensure data integrity during migration.
"""

import json
import pytest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.sql_models.models import Base
from database.repositories.conversation_repository import ConversationRepository
from database.repositories.memory_repository import MemoryRepository
from database.repositories.person_repository import PersonRepository
from database.repositories.chat_repository import ChatRepository
from database.repositories.settings_repository import SettingsRepository


@pytest.fixture
def mock_firestore_data():
    """Mock Firestore export data"""
    return {
        'export_metadata': {
            'uid': 'test-user-123',
            'export_timestamp': '2026-01-03T00:00:00+00:00',
            'export_version': '1.0',
            'source': 'firestore',
        },
        'conversations': [
            {
                'id': 'conv-001',
                'created_at': '2026-01-01T10:00:00+00:00',
                'started_at': '2026-01-01T10:00:00+00:00',
                'finished_at': '2026-01-01T10:15:00+00:00',
                'transcript_segments': [
                    {'text': 'Hello world', 'speaker': 'SPEAKER_0', 'start': 0.0, 'end': 1.5}
                ],
                'processing_status': 'completed',
                'language': 'en',
                'structured': {'title': 'Test Conversation', 'summary': 'A test'},
                'discarded': False,
                'deleted': False,
            },
            {
                'id': 'conv-002',
                'created_at': '2026-01-02T14:00:00+00:00',
                'started_at': '2026-01-02T14:00:00+00:00',
                'finished_at': '2026-01-02T14:30:00+00:00',
                'transcript_segments': [],
                'processing_status': 'completed',
                'language': 'en',
                'structured': {},
                'discarded': False,
                'deleted': False,
            },
        ],
        'memories': [
            {
                'id': 'mem-001',
                'created_at': '2026-01-01T10:20:00+00:00',
                'structured': {'text': 'User loves Python', 'category': 'preference'},
                'category': 'core',
                'deleted': False,
                'discarded': False,
            },
            {
                'id': 'mem-002',
                'created_at': '2026-01-02T15:00:00+00:00',
                'structured': {'text': 'User works in AI', 'category': 'work'},
                'category': 'core',
                'deleted': False,
                'discarded': False,
            },
        ],
        'people': [
            {
                'id': 'person-001',
                'name': 'Alice',
                'created_at': '2026-01-01T09:00:00+00:00',
                'updated_at': '2026-01-01T09:00:00+00:00',
                'speaker_embedding': [0.1, 0.2, 0.3],
            },
            {
                'id': 'person-002',
                'name': 'Bob',
                'created_at': '2026-01-01T09:00:00+00:00',
                'updated_at': '2026-01-02T10:00:00+00:00',
                'speaker_embedding': [0.4, 0.5, 0.6],
            },
        ],
        'messages': [
            {
                'id': 'msg-001',
                'session_id': 'session-001',
                'sender': 'user',
                'text': 'Hello AI',
                'created_at': '2026-01-01T11:00:00+00:00',
                'metadata': {},
            },
            {
                'id': 'msg-002',
                'session_id': 'session-001',
                'sender': 'ai',
                'text': 'Hello! How can I help?',
                'created_at': '2026-01-01T11:00:05+00:00',
                'metadata': {},
            },
            {
                'id': 'msg-003',
                'session_id': 'session-002',
                'sender': 'user',
                'text': 'What is the weather?',
                'created_at': '2026-01-02T16:00:00+00:00',
                'metadata': {},
            },
        ],
        'settings': {
            'language': 'en',
            'timezone': 'UTC',
            'notifications_enabled': True,
        },
    }


@pytest.fixture
def export_file(tmp_path, mock_firestore_data):
    """Create temporary export file"""
    export_path = tmp_path / 'export.json'
    with open(export_path, 'w') as f:
        json.dump(mock_firestore_data, f)
    return export_path


@pytest.fixture
def sql_db(tmp_path):
    """Create temporary SQLite database"""
    db_path = tmp_path / 'test.db'
    engine = create_engine(f'sqlite:///{db_path}')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    yield db
    db.close()


class TestExportFirestore:
    """Tests for export_firestore.py"""

    def test_serialize_timestamp(self):
        """Test timestamp serialization"""
        from tools.export_firestore import serialize_timestamp

        # Test datetime
        dt = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        result = serialize_timestamp(dt)
        assert result == '2026-01-01T12:00:00+00:00'

        # Test dict with datetime
        data = {'created_at': dt, 'name': 'Test'}
        result = serialize_timestamp(data)
        assert result['created_at'] == '2026-01-01T12:00:00+00:00'
        assert result['name'] == 'Test'

        # Test list
        data_list = [dt, 'test']
        result = serialize_timestamp(data_list)
        assert result[0] == '2026-01-01T12:00:00+00:00'
        assert result[1] == 'test'

    @patch('tools.export_firestore.db')
    def test_export_conversations(self, mock_db):
        """Test conversation export"""
        from tools.export_firestore import export_conversations

        # Mock Firestore data
        mock_doc1 = Mock()
        mock_doc1.id = 'conv-001'
        mock_doc1.to_dict.return_value = {
            'created_at': datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            'transcript_segments': [],
        }

        mock_collection = Mock()
        mock_collection.stream.return_value = [mock_doc1]
        mock_db.collection.return_value.document.return_value.collection.return_value = mock_collection

        # Export
        result = export_conversations('test-uid')

        # Verify
        assert len(result) == 1
        assert result[0]['id'] == 'conv-001'
        assert result[0]['created_at'] == '2026-01-01T10:00:00+00:00'

    @patch('tools.export_firestore.db')
    def test_export_memories(self, mock_db):
        """Test memory export"""
        from tools.export_firestore import export_memories

        # Mock Firestore data
        mock_doc1 = Mock()
        mock_doc1.id = 'mem-001'
        mock_doc1.to_dict.return_value = {
            'created_at': datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            'structured': {'text': 'Test memory'},
            'category': 'core',
        }

        mock_collection = Mock()
        mock_collection.stream.return_value = [mock_doc1]
        mock_db.collection.return_value.document.return_value.collection.return_value = mock_collection

        # Export
        result = export_memories('test-uid')

        # Verify
        assert len(result) == 1
        assert result[0]['id'] == 'mem-001'
        assert result[0]['category'] == 'core'


class TestImportSQL:
    """Tests for import_sql.py"""

    def test_parse_timestamp(self):
        """Test timestamp parsing"""
        from tools.import_sql import parse_timestamp

        # Test ISO format
        result = parse_timestamp('2026-01-01T10:00:00+00:00')
        assert result.year == 2026
        assert result.month == 1
        assert result.day == 1

        # Test ISO format with Z
        result = parse_timestamp('2026-01-01T10:00:00Z')
        assert result.year == 2026

        # Test None
        result = parse_timestamp(None)
        assert result is None

        # Test invalid
        result = parse_timestamp('invalid')
        assert result is None

    def test_import_conversations(self, sql_db, mock_firestore_data):
        """Test conversation import"""
        from tools.import_sql import import_conversations

        repo = ConversationRepository(sql_db)

        # Import
        count = import_conversations(
            mock_firestore_data['conversations'],
            repo,
            on_conflict='skip'
        )

        # Verify
        assert count == 2
        conversations = repo.list_conversations()
        assert len(conversations) == 2
        assert conversations[0]['id'] in ['conv-001', 'conv-002']

    def test_import_conversations_skip_duplicates(self, sql_db, mock_firestore_data):
        """Test conversation import with duplicate handling"""
        from tools.import_sql import import_conversations

        repo = ConversationRepository(sql_db)

        # First import
        count1 = import_conversations(
            mock_firestore_data['conversations'],
            repo,
            on_conflict='skip'
        )
        assert count1 == 2

        # Second import (should skip)
        count2 = import_conversations(
            mock_firestore_data['conversations'],
            repo,
            on_conflict='skip'
        )
        assert count2 == 0  # All skipped

        # Verify still only 2 conversations
        conversations = repo.list_conversations()
        assert len(conversations) == 2

    def test_import_memories(self, sql_db, mock_firestore_data):
        """Test memory import"""
        from tools.import_sql import import_memories

        repo = MemoryRepository(sql_db)

        # Import
        count = import_memories(
            mock_firestore_data['memories'],
            repo,
            on_conflict='skip'
        )

        # Verify
        assert count == 2
        memories = repo.list_memories()
        assert len(memories) == 2
        assert memories[0]['category'] == 'core'

    def test_import_people(self, sql_db, mock_firestore_data):
        """Test people import"""
        from tools.import_sql import import_people

        repo = PersonRepository(sql_db)

        # Import
        count = import_people(
            mock_firestore_data['people'],
            repo,
            on_conflict='skip'
        )

        # Verify
        assert count == 2
        people = repo.list_people()
        assert len(people) == 2
        assert people[0]['name'] in ['Alice', 'Bob']

    def test_import_messages(self, sql_db, mock_firestore_data):
        """Test message import"""
        from tools.import_sql import import_messages

        repo = ChatRepository(sql_db)

        # Import
        count = import_messages(
            mock_firestore_data['messages'],
            repo,
            on_conflict='skip'
        )

        # Verify
        assert count == 3
        sessions = repo.list_sessions()
        assert len(sessions) == 2  # 2 unique session IDs in mock data

        # Check messages in first session
        messages = repo.get_messages('session-001')
        assert len(messages) == 2
        assert messages[0]['content'] in ['Hello AI', 'Hello! How can I help?']

    def test_import_settings(self, sql_db, mock_firestore_data):
        """Test settings import"""
        from tools.import_sql import import_settings

        repo = SettingsRepository(sql_db)

        # Import
        count = import_settings(
            mock_firestore_data['settings'],
            repo,
            on_conflict='overwrite'
        )

        # Verify
        assert count == 3
        settings = repo.get_all_settings()
        assert settings['language'] == 'en'
        assert settings['timezone'] == 'UTC'
        assert settings['notifications_enabled'] is True


class TestEndToEndMigration:
    """End-to-end migration tests"""

    def test_full_migration_workflow(self, export_file, tmp_path):
        """Test complete export → import workflow"""
        from tools.import_sql import import_user_data

        # Create database
        db_path = tmp_path / 'migrated.db'
        engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(engine)

        # Import data
        stats = import_user_data(export_file, engine, on_conflict='skip')

        # Verify import stats
        assert stats['conversations'] == 2
        assert stats['memories'] == 2
        assert stats['people'] == 2
        assert stats['messages'] == 3
        assert stats['settings'] == 3

        # Verify data integrity
        Session = sessionmaker(bind=engine)
        db = Session()

        conv_repo = ConversationRepository(db)
        conversations = conv_repo.list_conversations()
        assert len(conversations) == 2
        assert conversations[0]['language'] == 'en'

        mem_repo = MemoryRepository(db)
        memories = mem_repo.list_memories()
        assert len(memories) == 2

        person_repo = PersonRepository(db)
        people = person_repo.list_people()
        assert len(people) == 2

        chat_repo = ChatRepository(db)
        sessions = chat_repo.list_sessions()
        assert len(sessions) == 2

        settings_repo = SettingsRepository(db)
        settings = settings_repo.get_all_settings()
        assert settings['language'] == 'en'

        db.close()

    def test_migration_preserves_relationships(self, export_file, tmp_path):
        """Test that relationships are preserved during migration"""
        from tools.import_sql import import_user_data

        # Create database
        db_path = tmp_path / 'migrated.db'
        engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(engine)

        # Import data
        import_user_data(export_file, engine, on_conflict='skip')

        # Verify relationships
        Session = sessionmaker(bind=engine)
        db = Session()

        chat_repo = ChatRepository(db)

        # Check session-message relationship
        messages = chat_repo.get_messages('session-001')
        assert len(messages) == 2
        for msg in messages:
            assert msg['session_id'] == 'session-001'

        db.close()

    def test_migration_handles_empty_export(self, tmp_path):
        """Test migration with empty export data"""
        from tools.import_sql import import_user_data

        # Create empty export
        empty_export = tmp_path / 'empty_export.json'
        empty_data = {
            'export_metadata': {
                'uid': 'test-user',
                'export_timestamp': '2026-01-03T00:00:00+00:00',
                'export_version': '1.0',
                'source': 'firestore',
            },
            'conversations': [],
            'memories': [],
            'people': [],
            'messages': [],
            'settings': {},
        }
        with open(empty_export, 'w') as f:
            json.dump(empty_data, f)

        # Create database
        db_path = tmp_path / 'empty.db'
        engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(engine)

        # Import (should not fail)
        stats = import_user_data(empty_export, engine, on_conflict='skip')

        # Verify
        assert stats['conversations'] == 0
        assert stats['memories'] == 0
        assert stats['people'] == 0
        assert stats['messages'] == 0
        assert stats['settings'] == 0
