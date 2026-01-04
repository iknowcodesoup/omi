#!/usr/bin/env python3
"""
Firestore Export Tool for Single-User Migration

This tool exports all user data from Firestore (multi-user architecture)
to a JSON file that can be imported into the single-user SQL database.

Usage:
    python export_firestore.py --uid USER_ID --output export.json [--include-audio]

Requirements:
    - Firebase Admin SDK credentials (GOOGLE_APPLICATION_CREDENTIALS environment variable)
    - Firestore database access
    - Optional: GCS access for audio file downloads
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from google.cloud import firestore
from google.cloud import storage
from database._client import db


def serialize_timestamp(obj):
    """Convert Firestore timestamps to ISO format strings"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif hasattr(obj, 'timestamp'):  # Firestore Timestamp
        return datetime.fromtimestamp(obj.timestamp()).isoformat()
    elif isinstance(obj, dict):
        return {k: serialize_timestamp(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [serialize_timestamp(item) for item in obj]
    return obj


def export_conversations(uid: str) -> List[Dict[str, Any]]:
    """Export all conversations for a user"""
    print(f"Exporting conversations for user {uid}...")
    conversations_ref = db.collection('users').document(uid).collection('conversations')
    conversations = []

    for doc in conversations_ref.stream():
        conversation_data = doc.to_dict()
        conversation_data['id'] = doc.id
        conversations.append(serialize_timestamp(conversation_data))

    print(f"  ✓ Exported {len(conversations)} conversations")
    return conversations


def export_memories(uid: str) -> List[Dict[str, Any]]:
    """Export all memories for a user"""
    print(f"Exporting memories for user {uid}...")
    memories_ref = db.collection('users').document(uid).collection('memories')
    memories = []

    for doc in memories_ref.stream():
        memory_data = doc.to_dict()
        memory_data['id'] = doc.id
        memories.append(serialize_timestamp(memory_data))

    print(f"  ✓ Exported {len(memories)} memories")
    return memories


def export_people(uid: str) -> List[Dict[str, Any]]:
    """Export all people for a user"""
    print(f"Exporting people for user {uid}...")
    people_ref = db.collection('users').document(uid).collection('people')
    people = []

    for doc in people_ref.stream():
        person_data = doc.to_dict()
        person_data['id'] = doc.id
        people.append(serialize_timestamp(person_data))

    print(f"  ✓ Exported {len(people)} people")
    return people


def export_messages(uid: str) -> List[Dict[str, Any]]:
    """Export all chat messages for a user"""
    print(f"Exporting chat messages for user {uid}...")
    messages_ref = db.collection('users').document(uid).collection('messages')
    messages = []

    for doc in messages_ref.stream():
        message_data = doc.to_dict()
        message_data['id'] = doc.id
        messages.append(serialize_timestamp(message_data))

    print(f"  ✓ Exported {len(messages)} messages")
    return messages


def export_user_settings(uid: str) -> Dict[str, Any]:
    """Export user settings (preferences, language, etc.)"""
    print(f"Exporting user settings for user {uid}...")
    user_ref = db.collection('users').document(uid)
    user_doc = user_ref.get()

    settings = {}
    if user_doc.exists:
        user_data = user_doc.to_dict()
        # Extract relevant settings (avoid sensitive auth data)
        settings_keys = [
            'language',
            'timezone',
            'notifications_enabled',
            'theme',
            'preferences',
        ]
        for key in settings_keys:
            if key in user_data:
                settings[key] = serialize_timestamp(user_data[key])

    print(f"  ✓ Exported {len(settings)} settings")
    return settings


def list_audio_files(uid: str, storage_client: Optional[storage.Client] = None) -> List[str]:
    """List all audio files for a user in GCS"""
    if not storage_client:
        return []

    print(f"Listing audio files for user {uid}...")
    bucket_name = os.getenv('BUCKET_NAME', 'omi-audio')

    try:
        bucket = storage_client.bucket(bucket_name)
        blobs = bucket.list_blobs(prefix=f'recordings/{uid}/')
        audio_files = [blob.name for blob in blobs]
        print(f"  ✓ Found {len(audio_files)} audio files")
        return audio_files
    except Exception as e:
        print(f"  ⚠ Warning: Could not list audio files: {e}")
        return []


def download_audio_files(
    uid: str,
    audio_files: List[str],
    output_dir: Path,
    storage_client: storage.Client
):
    """Download audio files from GCS to local directory"""
    print(f"Downloading {len(audio_files)} audio files...")
    bucket_name = os.getenv('BUCKET_NAME', 'omi-audio')
    bucket = storage_client.bucket(bucket_name)

    audio_dir = output_dir / 'audio'
    audio_dir.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    for blob_name in audio_files:
        try:
            blob = bucket.blob(blob_name)
            # Preserve directory structure
            local_path = audio_dir / blob_name.replace(f'recordings/{uid}/', '')
            local_path.parent.mkdir(parents=True, exist_ok=True)

            blob.download_to_filename(str(local_path))
            downloaded += 1

            if downloaded % 10 == 0:
                print(f"  Downloaded {downloaded}/{len(audio_files)} files...")
        except Exception as e:
            print(f"  ⚠ Warning: Could not download {blob_name}: {e}")

    print(f"  ✓ Downloaded {downloaded} audio files")


def export_user_data(uid: str, include_audio: bool = False) -> Dict[str, Any]:
    """Export all user data from Firestore"""
    print(f"\n{'='*60}")
    print(f"Starting export for user: {uid}")
    print(f"{'='*60}\n")

    export_data = {
        'export_metadata': {
            'uid': uid,
            'export_timestamp': datetime.now().isoformat(),
            'export_version': '1.0',
            'source': 'firestore',
        },
        'conversations': export_conversations(uid),
        'memories': export_memories(uid),
        'people': export_people(uid),
        'messages': export_messages(uid),
        'settings': export_user_settings(uid),
    }

    # Optional: List audio files
    if include_audio:
        try:
            storage_client = storage.Client()
            audio_files = list_audio_files(uid, storage_client)
            export_data['audio_files'] = audio_files
        except Exception as e:
            print(f"  ⚠ Warning: Could not access storage: {e}")
            export_data['audio_files'] = []

    print(f"\n{'='*60}")
    print(f"Export Summary:")
    print(f"  - Conversations: {len(export_data['conversations'])}")
    print(f"  - Memories: {len(export_data['memories'])}")
    print(f"  - People: {len(export_data['people'])}")
    print(f"  - Messages: {len(export_data['messages'])}")
    print(f"  - Settings: {len(export_data['settings'])}")
    if include_audio:
        print(f"  - Audio Files: {len(export_data.get('audio_files', []))}")
    print(f"{'='*60}\n")

    return export_data


def main():
    parser = argparse.ArgumentParser(
        description='Export user data from Firestore for single-user migration'
    )
    parser.add_argument(
        '--uid',
        required=True,
        help='Firebase User ID to export'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Output JSON file path'
    )
    parser.add_argument(
        '--include-audio',
        action='store_true',
        help='Include audio file list (requires GCS access)'
    )
    parser.add_argument(
        '--download-audio',
        action='store_true',
        help='Download audio files to output directory (requires GCS access)'
    )

    args = parser.parse_args()

    # Validate Firebase credentials
    if not os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
        print("Error: GOOGLE_APPLICATION_CREDENTIALS environment variable not set")
        print("Please set it to the path of your Firebase service account key JSON file")
        sys.exit(1)

    # Export data
    try:
        export_data = export_user_data(args.uid, args.include_audio or args.download_audio)

        # Download audio files if requested
        if args.download_audio:
            output_path = Path(args.output)
            output_dir = output_path.parent
            storage_client = storage.Client()
            download_audio_files(
                args.uid,
                export_data.get('audio_files', []),
                output_dir,
                storage_client
            )

        # Write JSON export
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        print(f"✓ Export complete: {output_path}")
        print(f"  File size: {output_path.stat().st_size / 1024:.2f} KB")

    except Exception as e:
        print(f"\n❌ Export failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
