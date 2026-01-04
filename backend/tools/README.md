# Migration Tools for Single-User Transformation

This directory contains tools for migrating data from the multi-user Firestore architecture to the single-user SQL architecture.

## Overview

The migration process consists of two main steps:

1. **Export**: Extract all user data from Firestore and save to a JSON file
2. **Import**: Load the JSON file into a new SQL database (SQLite or PostgreSQL)

## Prerequisites

### For Export (Firestore → JSON)

- Firebase Admin SDK credentials
- Access to Firestore database
- Python 3.8+ with required packages:
  ```bash
  pip install firebase-admin google-cloud-firestore google-cloud-storage
  ```

### For Import (JSON → SQL)

- Python 3.8+ with required packages:
  ```bash
  pip install sqlalchemy psycopg2-binary  # For PostgreSQL
  # OR
  pip install sqlalchemy  # For SQLite (built-in)
  ```

## Step 1: Export from Firestore

### Setup

1. **Obtain Firebase Service Account Key**
   - Go to Firebase Console → Project Settings → Service Accounts
   - Click "Generate New Private Key"
   - Save the JSON file securely

2. **Set Environment Variable**
   ```bash
   # Linux/macOS
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/serviceAccountKey.json"

   # Windows
   set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\serviceAccountKey.json
   ```

### Basic Export

Export user data to a JSON file:

```bash
python export_firestore.py \
  --uid YOUR_FIREBASE_USER_ID \
  --output /path/to/export.json
```

**Example:**
```bash
python export_firestore.py \
  --uid "abc123xyz" \
  --output "./my_omi_data.json"
```

### Export with Audio File List

To include a list of audio files (requires GCS access):

```bash
python export_firestore.py \
  --uid YOUR_FIREBASE_USER_ID \
  --output ./export.json \
  --include-audio
```

### Export and Download Audio Files

To download all audio files to a local directory:

```bash
python export_firestore.py \
  --uid YOUR_FIREBASE_USER_ID \
  --output ./export.json \
  --download-audio
```

This will:
- Create an `audio/` directory next to the export JSON
- Download all audio files preserving the directory structure
- List audio files in the export JSON

### Export Output

The export creates a JSON file with the following structure:

```json
{
  "export_metadata": {
    "uid": "abc123xyz",
    "export_timestamp": "2026-01-03T10:30:00+00:00",
    "export_version": "1.0",
    "source": "firestore"
  },
  "conversations": [...],
  "memories": [...],
  "people": [...],
  "messages": [...],
  "settings": {...},
  "audio_files": [...]  // Optional, if --include-audio or --download-audio used
}
```

## Step 2: Import to SQL Database

### Import to SQLite (Default)

Import data into a local SQLite database:

```bash
python import_sql.py \
  --input ./export.json \
  --database-type sqlite \
  --database-path ./omi.db \
  --create-tables
```

**First-time import (creates database):**
```bash
python import_sql.py \
  --input ./my_omi_data.json \
  --create-tables
```

This will create `omi.db` in the current directory.

### Import to PostgreSQL

Import data into a PostgreSQL database:

```bash
python import_sql.py \
  --input ./export.json \
  --database-type postgresql \
  --database-url "postgresql://username:password@localhost:5432/omi" \
  --create-tables
```

**Example with Docker PostgreSQL:**
```bash
# Start PostgreSQL
docker run -d \
  --name omi-postgres \
  -e POSTGRES_PASSWORD=mypassword \
  -e POSTGRES_DB=omi \
  -p 5432:5432 \
  postgres:15

# Import data
python import_sql.py \
  --input ./export.json \
  --database-type postgresql \
  --database-url "postgresql://postgres:mypassword@localhost:5432/omi" \
  --create-tables
```

### Handling Conflicts

By default, existing records are **skipped**. To overwrite existing records:

```bash
python import_sql.py \
  --input ./export.json \
  --on-conflict overwrite
```

**Conflict Strategies:**
- `skip` (default): Skip records that already exist
- `overwrite`: Delete existing records and import new ones

## Complete Migration Example

### Scenario: Migrate from Firebase to Local SQLite

1. **Export from Firestore**
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="./serviceAccountKey.json"

   python export_firestore.py \
     --uid "myuser123" \
     --output ./migration_2026-01-03.json \
     --download-audio
   ```

2. **Verify Export**
   ```bash
   # Check file size
   ls -lh migration_2026-01-03.json

   # Check record counts
   cat migration_2026-01-03.json | jq '.conversations | length'
   cat migration_2026-01-03.json | jq '.memories | length'
   ```

3. **Import to SQLite**
   ```bash
   python import_sql.py \
     --input ./migration_2026-01-03.json \
     --database-path ./omi_production.db \
     --create-tables
   ```

4. **Verify Import**
   ```bash
   # Install sqlite3 CLI if not available
   sudo apt install sqlite3  # Linux
   brew install sqlite3      # macOS

   # Check tables
   sqlite3 omi_production.db ".tables"

   # Count records
   sqlite3 omi_production.db "SELECT COUNT(*) FROM conversations;"
   sqlite3 omi_production.db "SELECT COUNT(*) FROM memories;"
   ```

5. **Configure Backend**
   ```bash
   # Set environment variables for single-user backend
   export DATABASE_TYPE=sqlite
   export DATABASE_PATH=./omi_production.db

   # Start backend
   cd backend
   uvicorn main:app --reload
   ```

## Troubleshooting

### Export Issues

**Error: GOOGLE_APPLICATION_CREDENTIALS not set**
```
Solution: Set the environment variable pointing to your service account key JSON file.
```

**Error: Permission denied when accessing Firestore**
```
Solution: Ensure your service account has "Cloud Datastore User" or "Firebase Admin" role.
```

**Error: No data found for user**
```
Solution: Verify the UID is correct. Check Firebase Console → Authentication for the correct UID.
```

### Import Issues

**Error: Table already exists**
```
Solution: Remove --create-tables flag if tables already exist, or drop tables first.
```

**Error: Constraint violation (duplicate primary key)**
```
Solution: Use --on-conflict skip or --on-conflict overwrite to handle duplicates.
```

**Error: Invalid timestamp format**
```
Solution: The export may be from an old version. Check export_version in metadata.
```

### Data Integrity Issues

**Missing conversations after import**
```
Solution: Check import logs for warnings. Some conversations may have failed validation.
```

**Messages not linked to sessions**
```
Solution: Ensure chat sessions were imported before messages. Re-run import if needed.
```

## Advanced Usage

### Incremental Migration

To migrate additional data without duplicating existing records:

```bash
# Export new data
python export_firestore.py \
  --uid "myuser123" \
  --output ./incremental_export.json

# Import with skip strategy (default)
python import_sql.py \
  --input ./incremental_export.json \
  --on-conflict skip
```

### Dry Run (Validation)

To test the import without committing to database:

```bash
# Export to temporary database
python import_sql.py \
  --input ./export.json \
  --database-path ./test_migration.db \
  --create-tables

# If successful, delete test database
rm test_migration.db
```

### Batch Migration (Multiple Users)

For migrating multiple users (if transitioning from multi-user Firestore):

```bash
#!/bin/bash
# migrate_all_users.sh

UIDS=("user1-uid" "user2-uid" "user3-uid")

for uid in "${UIDS[@]}"; do
  echo "Exporting $uid..."
  python export_firestore.py \
    --uid "$uid" \
    --output "./exports/${uid}.json"

  echo "Importing $uid..."
  python import_sql.py \
    --input "./exports/${uid}.json" \
    --on-conflict skip
done
```

**Note**: For single-user architecture, only export ONE user's data.

## Data Mapping

### Firestore → SQL Field Mapping

| Firestore Collection | SQL Table | Notes |
|---------------------|-----------|-------|
| `users/{uid}/conversations` | `conversations` | No `user_id` field in SQL |
| `users/{uid}/memories` | `memories` | No `user_id` field in SQL |
| `users/{uid}/people` | `people` | No `user_id` field in SQL |
| `users/{uid}/messages` | `messages` | Grouped by `session_id` |
| User document fields | `settings` | Key-value store |

### Field Transformations

- **Timestamps**: Firestore Timestamp → ISO 8601 string → Python datetime
- **Encrypted Data**: Remains encrypted (single-user uses same encryption)
- **Compressed Transcripts**: Preserved as-is
- **Embeddings**: Stored as JSON arrays in SQL

## Security Considerations

1. **Protect Export Files**: Export JSON contains sensitive user data. Store securely and delete after migration.
2. **Service Account Keys**: Never commit service account keys to version control.
3. **Database Backups**: Always backup your database before running imports with `--on-conflict overwrite`.
4. **Network Security**: When using PostgreSQL, ensure secure connection strings (SSL recommended).

## Testing

Run the migration test suite:

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run migration tests
pytest backend/tests/test_migration.py -v

# Run with coverage
pytest backend/tests/test_migration.py -v --cov=backend.tools --cov-report=term-missing
```

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review [IMPLEMENTATION_STATUS.md](../../specs/001-single-user-transformation/IMPLEMENTATION_STATUS.md)
3. Open an issue on GitHub

## Changelog

### Version 1.0 (2026-01-03)
- Initial release
- Firestore export tool
- SQL import tool (SQLite and PostgreSQL)
- Migration tests
- Documentation

---

**Last Updated**: 2026-01-03
