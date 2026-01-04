#!/usr/bin/env python3
"""
SQL Import Tool for Single-User Migration

This tool imports user data from a JSON export file (created by export_firestore.py)
into the single-user SQL database (SQLite or PostgreSQL).

Usage:
    python import_sql.py --input export.json [--database-type sqlite] [--database-path omi.db]
    python import_sql.py --input export.json --database-type postgresql --database-url postgresql://...

Requirements:
    - JSON export file from export_firestore.py
    - SQLite or PostgreSQL database
    - SQLAlchemy and database drivers installed
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.sql_models.models import Base, Conversation, Memory, Person, ChatSession, Message, Setting
from database.repositories.conversation_repository import ConversationRepository
from database.repositories.memory_repository import MemoryRepository
from database.repositories.person_repository import PersonRepository
from database.repositories.chat_repository import ChatRepository
from database.repositories.settings_repository import SettingsRepository


def parse_timestamp(timestamp_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO format timestamp string to datetime"""
    if not timestamp_str:
        return None
    try:
        # Handle various ISO formats
        if 'T' in timestamp_str:
            # ISO format with T separator
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1] + '+00:00'
            return datetime.fromisoformat(timestamp_str)
        else:
            # Try parsing as timestamp float
            return datetime.fromtimestamp(float(timestamp_str))
    except (ValueError, TypeError) as e:
        print(f"  ⚠ Warning: Could not parse timestamp '{timestamp_str}': {e}")
        return None


def import_conversations(
    conversations: List[Dict[str, Any]],
    repo: ConversationRepository,
    on_conflict: str = 'skip'
) -> int:
    """Import conversations into SQL database"""
    print(f"Importing {len(conversations)} conversations...")
    imported = 0
    skipped = 0

    for conv_data in conversations:
        try:
            # Check if conversation already exists
            existing = repo.get_conversation(conv_data['id'])
            if existing:
                if on_conflict == 'skip':
                    skipped += 1
                    continue
                elif on_conflict == 'overwrite':
                    repo.delete_conversation(conv_data['id'])

            # Map Firestore fields to SQL model
            conversation = Conversation(
                id=conv_data['id'],
                created_at=parse_timestamp(conv_data.get('created_at')) or datetime.now(),
                started_at=parse_timestamp(conv_data.get('started_at')),
                finished_at=parse_timestamp(conv_data.get('finished_at')),
                transcript_segments=conv_data.get('transcript_segments', []),
                processing_status=conv_data.get('processing_status', 'completed'),
                processing_memory_id=conv_data.get('processing_memory_id'),
                language=conv_data.get('language', 'en'),
                structured_data=conv_data.get('structured', {}),
                geolocation=conv_data.get('geolocation'),
                photos=conv_data.get('photos', []),
                discarded=conv_data.get('discarded', False),
                deleted=conv_data.get('deleted', False),
            )

            repo.db.add(conversation)
            imported += 1

            if imported % 100 == 0:
                repo.db.commit()
                print(f"  Imported {imported}/{len(conversations)} conversations...")

        except Exception as e:
            print(f"  ⚠ Warning: Could not import conversation {conv_data.get('id')}: {e}")

    repo.db.commit()
    print(f"  ✓ Imported {imported} conversations ({skipped} skipped)")
    return imported


def import_memories(
    memories: List[Dict[str, Any]],
    repo: MemoryRepository,
    on_conflict: str = 'skip'
) -> int:
    """Import memories into SQL database"""
    print(f"Importing {len(memories)} memories...")
    imported = 0
    skipped = 0

    for mem_data in memories:
        try:
            # Check if memory already exists
            existing = repo.get_memory(mem_data['id'])
            if existing:
                if on_conflict == 'skip':
                    skipped += 1
                    continue
                elif on_conflict == 'overwrite':
                    repo.delete_memory(mem_data['id'])

            # Map Firestore fields to SQL model
            memory = Memory(
                id=mem_data['id'],
                created_at=parse_timestamp(mem_data.get('created_at')) or datetime.now(),
                structured_data=mem_data.get('structured', {}),
                category=mem_data.get('category', 'other'),
                deleted=mem_data.get('deleted', False),
                discarded=mem_data.get('discarded', False),
            )

            repo.db.add(memory)
            imported += 1

            if imported % 100 == 0:
                repo.db.commit()
                print(f"  Imported {imported}/{len(memories)} memories...")

        except Exception as e:
            print(f"  ⚠ Warning: Could not import memory {mem_data.get('id')}: {e}")

    repo.db.commit()
    print(f"  ✓ Imported {imported} memories ({skipped} skipped)")
    return imported


def import_people(
    people: List[Dict[str, Any]],
    repo: PersonRepository,
    on_conflict: str = 'skip'
) -> int:
    """Import people into SQL database"""
    print(f"Importing {len(people)} people...")
    imported = 0
    skipped = 0

    for person_data in people:
        try:
            # Check if person already exists
            existing = repo.get_person(person_data['id'])
            if existing:
                if on_conflict == 'skip':
                    skipped += 1
                    continue
                elif on_conflict == 'overwrite':
                    repo.delete_person(person_data['id'])

            # Map Firestore fields to SQL model
            person = Person(
                id=person_data['id'],
                name=person_data.get('name', 'Unknown'),
                created_at=parse_timestamp(person_data.get('created_at')) or datetime.now(),
                updated_at=parse_timestamp(person_data.get('updated_at')) or datetime.now(),
                speaker_embedding=person_data.get('speaker_embedding'),
            )

            repo.db.add(person)
            imported += 1

        except Exception as e:
            print(f"  ⚠ Warning: Could not import person {person_data.get('id')}: {e}")

    repo.db.commit()
    print(f"  ✓ Imported {imported} people ({skipped} skipped)")
    return imported


def import_messages(
    messages: List[Dict[str, Any]],
    repo: ChatRepository,
    on_conflict: str = 'skip'
) -> int:
    """Import chat messages into SQL database"""
    print(f"Importing {len(messages)} messages...")

    # Group messages by session (or create default session)
    session_messages = {}
    default_session_id = None

    for msg_data in messages:
        session_id = msg_data.get('session_id')
        if not session_id:
            # Create default session if needed
            if not default_session_id:
                session = repo.create_session()
                default_session_id = session['id']
                print(f"  Created default chat session: {default_session_id}")
            session_id = default_session_id

        if session_id not in session_messages:
            session_messages[session_id] = []
        session_messages[session_id].append(msg_data)

    imported = 0
    skipped = 0

    for session_id, msgs in session_messages.items():
        try:
            # Check if session exists, create if not
            session = repo.get_session(session_id)
            if not session:
                # Create session with appropriate timestamp
                first_msg_time = parse_timestamp(msgs[0].get('created_at'))
                chat_session = ChatSession(
                    id=session_id,
                    created_at=first_msg_time or datetime.now(),
                )
                repo.db.add(chat_session)
                repo.db.commit()

            # Import messages for this session
            for msg_data in msgs:
                try:
                    # Map Firestore fields to SQL model
                    message = Message(
                        id=msg_data['id'],
                        session_id=session_id,
                        role=msg_data.get('sender', 'user'),  # 'sender' in Firestore -> 'role' in SQL
                        content=msg_data.get('text', ''),     # 'text' in Firestore -> 'content' in SQL
                        created_at=parse_timestamp(msg_data.get('created_at')) or datetime.now(),
                        message_metadata=msg_data.get('metadata', {}),
                    )

                    repo.db.add(message)
                    imported += 1

                except Exception as e:
                    print(f"  ⚠ Warning: Could not import message {msg_data.get('id')}: {e}")

            if imported % 100 == 0:
                repo.db.commit()
                print(f"  Imported {imported}/{len(messages)} messages...")

        except Exception as e:
            print(f"  ⚠ Warning: Could not import session {session_id}: {e}")

    repo.db.commit()
    print(f"  ✓ Imported {imported} messages in {len(session_messages)} sessions ({skipped} skipped)")
    return imported


def import_settings(
    settings: Dict[str, Any],
    repo: SettingsRepository,
    on_conflict: str = 'overwrite'
) -> int:
    """Import user settings into SQL database"""
    print(f"Importing {len(settings)} settings...")
    imported = 0

    for key, value in settings.items():
        try:
            # Settings are typically overwritten
            repo.set_setting(key, value)
            imported += 1
        except Exception as e:
            print(f"  ⚠ Warning: Could not import setting '{key}': {e}")

    print(f"  ✓ Imported {imported} settings")
    return imported


def import_user_data(
    export_file: Path,
    engine,
    on_conflict: str = 'skip'
) -> Dict[str, int]:
    """Import all user data from JSON export into SQL database"""
    print(f"\n{'='*60}")
    print(f"Starting import from: {export_file}")
    print(f"{'='*60}\n")

    # Load export data
    with open(export_file, 'r', encoding='utf-8') as f:
        export_data = json.load(f)

    # Validate export format
    if 'export_metadata' not in export_data:
        raise ValueError("Invalid export file: missing export_metadata")

    metadata = export_data['export_metadata']
    print(f"Export Info:")
    print(f"  - Source UID: {metadata.get('uid')}")
    print(f"  - Export Date: {metadata.get('export_timestamp')}")
    print(f"  - Export Version: {metadata.get('export_version')}")
    print(f"  - Source: {metadata.get('source')}\n")

    # Create database session
    Session = sessionmaker(bind=engine)
    db = Session()

    # Create repositories
    conv_repo = ConversationRepository(db)
    mem_repo = MemoryRepository(db)
    person_repo = PersonRepository(db)
    chat_repo = ChatRepository(db)
    settings_repo = SettingsRepository(db)

    # Import data
    stats = {}

    try:
        stats['conversations'] = import_conversations(
            export_data.get('conversations', []),
            conv_repo,
            on_conflict
        )

        stats['memories'] = import_memories(
            export_data.get('memories', []),
            mem_repo,
            on_conflict
        )

        stats['people'] = import_people(
            export_data.get('people', []),
            person_repo,
            on_conflict
        )

        stats['messages'] = import_messages(
            export_data.get('messages', []),
            chat_repo,
            on_conflict
        )

        stats['settings'] = import_settings(
            export_data.get('settings', {}),
            settings_repo,
            on_conflict='overwrite'  # Always overwrite settings
        )

        db.commit()

    except Exception as e:
        print(f"\n❌ Import failed, rolling back: {e}")
        db.rollback()
        raise
    finally:
        db.close()

    print(f"\n{'='*60}")
    print(f"Import Summary:")
    print(f"  - Conversations: {stats.get('conversations', 0)}")
    print(f"  - Memories: {stats.get('memories', 0)}")
    print(f"  - People: {stats.get('people', 0)}")
    print(f"  - Messages: {stats.get('messages', 0)}")
    print(f"  - Settings: {stats.get('settings', 0)}")
    print(f"{'='*60}\n")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description='Import user data from JSON export into SQL database'
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Input JSON export file path'
    )
    parser.add_argument(
        '--database-type',
        choices=['sqlite', 'postgresql'],
        default='sqlite',
        help='Database type (default: sqlite)'
    )
    parser.add_argument(
        '--database-path',
        help='SQLite database file path (default: omi.db)'
    )
    parser.add_argument(
        '--database-url',
        help='PostgreSQL database URL (e.g., postgresql://user:pass@localhost/omi)'
    )
    parser.add_argument(
        '--on-conflict',
        choices=['skip', 'overwrite'],
        default='skip',
        help='How to handle existing records (default: skip)'
    )
    parser.add_argument(
        '--create-tables',
        action='store_true',
        help='Create database tables if they don\'t exist'
    )

    args = parser.parse_args()

    # Validate input file
    export_file = Path(args.input)
    if not export_file.exists():
        print(f"Error: Input file not found: {export_file}")
        sys.exit(1)

    # Create database engine
    if args.database_type == 'sqlite':
        db_path = args.database_path or 'omi.db'
        database_url = f'sqlite:///{db_path}'
        print(f"Using SQLite database: {db_path}")
    elif args.database_type == 'postgresql':
        if not args.database_url:
            print("Error: --database-url required for PostgreSQL")
            sys.exit(1)
        database_url = args.database_url
        print(f"Using PostgreSQL database")
    else:
        print(f"Error: Unsupported database type: {args.database_type}")
        sys.exit(1)

    try:
        engine = create_engine(database_url)

        # Create tables if requested
        if args.create_tables:
            print("Creating database tables...")
            Base.metadata.create_all(engine)
            print("  ✓ Tables created\n")

        # Import data
        stats = import_user_data(export_file, engine, args.on_conflict)

        print(f"✓ Import complete!")

    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
