# Implementation Checklist: Single-User Transformation

> Part of [Single-User Transformation](README.md)
> Use this checklist to track progress during implementation

---

## Phase 1: Backend Database Layer

### Database Models (SQLAlchemy)

- [ ] Create `backend/database/models.py`
  - [ ] `Conversation` model (id, created_at, transcript_segments, processing_status, etc.)
  - [ ] `Memory` model (id, created_at, structured_data, category, etc.)
  - [ ] `Person` model (id, name, speaker_embedding, etc.)
  - [ ] `ChatSession` model (id, created_at)
  - [ ] `Message` model (id, session_id FK, role, content, created_at)
  - [ ] `Setting` model (key PK, value JSONB)
  - [ ] **Verify**: NO user_id columns in any model

### Repository Layer

- [ ] Create `backend/database/repositories/base.py`
  - [ ] `BaseRepository` abstract class
  - [ ] CRUD method interfaces

- [ ] Create `backend/database/repositories/conversation_repository.py`
  - [ ] `list_conversations()` - no user_id parameter
  - [ ] `get_conversation(conversation_id)`
  - [ ] `create_conversation(data)`
  - [ ] `update_conversation(conversation_id, data)`
  - [ ] `delete_conversation(conversation_id)`

- [ ] Create `backend/database/repositories/memory_repository.py`
  - [ ] `list_memories(filters)` - no user_id parameter
  - [ ] `get_memory(memory_id)`
  - [ ] `create_memory(data)`
  - [ ] `update_memory(memory_id, data)`
  - [ ] `delete_memory(memory_id)`

- [ ] Create `backend/database/repositories/people_repository.py`
  - [ ] `list_people()` - no user_id parameter
  - [ ] `get_person(person_id)`
  - [ ] `create_person(data)`
  - [ ] `update_person(person_id, data)`
  - [ ] `delete_person(person_id)`

- [ ] Create `backend/database/repositories/chat_repository.py`
  - [ ] `list_sessions()`
  - [ ] `get_session(session_id)`
  - [ ] `create_session()`
  - [ ] `list_messages(session_id)`
  - [ ] `create_message(session_id, role, content)`

- [ ] Create `backend/database/repositories/settings_repository.py`
  - [ ] `get_setting(key, default=None)`
  - [ ] `set_setting(key, value)`
  - [ ] `get_all_settings()`

### Database Connection

- [ ] Create `backend/database/connection.py`
  - [ ] `get_database_engine()` - returns SQLAlchemy engine
  - [ ] Support `DATABASE_TYPE=sqlite`
  - [ ] Support `DATABASE_TYPE=postgresql`
  - [ ] Read `DATABASE_PATH` for SQLite
  - [ ] Read `DATABASE_URL` for PostgreSQL

### Database Migrations

- [ ] Set up Alembic for schema migrations
  - [ ] `alembic init migrations`
  - [ ] Create initial migration with all tables
  - [ ] Test migration: empty DB → full schema

### Unit Tests

- [ ] Create `backend/tests/test_repositories.py`
  - [ ] Test conversation repository (in-memory SQLite)
  - [ ] Test memory repository
  - [ ] Test people repository
  - [ ] Test chat repository
  - [ ] Test settings repository
  - [ ] **Verify**: All tests pass with SQLite
  - [ ] **Verify**: All tests pass with PostgreSQL (if implemented)

---

## Phase 2: Backend API Layer

### Remove Authentication Middleware

- [ ] Edit `backend/main.py`
  - [ ] Remove `auth` imports
  - [ ] Remove authentication middleware
  - [ ] Remove Firebase initialization
  - [ ] **Verify**: App starts without Firebase credentials

### Update Conversations Router

- [ ] Edit `backend/routers/conversations.py`
  - [ ] Remove `uid: str = Depends(auth.get_current_user_uid)` from all endpoints
  - [ ] Update `GET /v1/conversations` - use `conversation_repository.list_conversations()`
  - [ ] Update `POST /v1/conversations` - no user_id in creation
  - [ ] Update `GET /v1/conversations/{conversation_id}` - no user check
  - [ ] Update `DELETE /v1/conversations/{conversation_id}` - no user check
  - [ ] **Verify**: No Firestore queries remain

### Update Memories Router

- [ ] Edit `backend/routers/memories.py`
  - [ ] Remove `uid: str = Depends(auth.get_current_user_uid)` from all endpoints
  - [ ] Update `GET /v1/memories` - use `memory_repository.list_memories()`
  - [ ] Update `POST /v1/memories` - no user_id in creation
  - [ ] Update `GET /v1/memories/{memory_id}` - no user check
  - [ ] Update `DELETE /v1/memories/{memory_id}` - no user check
  - [ ] **Verify**: No Firestore queries remain

### Update People Router

- [ ] Edit `backend/routers/people.py`
  - [ ] Remove `uid: str = Depends(auth.get_current_user_uid)` from all endpoints
  - [ ] Update `GET /v1/people` - use `people_repository.list_people()`
  - [ ] Update `POST /v1/people` - no user_id in creation
  - [ ] Update `GET /v1/people/{person_id}` - no user check
  - [ ] Update `DELETE /v1/people/{person_id}` - no user check
  - [ ] **Verify**: No Firestore queries remain

### Update Chat Router

- [ ] Edit `backend/routers/chat.py`
  - [ ] Remove `uid: str = Depends(auth.get_current_user_uid)` from all endpoints
  - [ ] Update `GET /v1/chat/sessions` - use `chat_repository.list_sessions()`
  - [ ] Update `POST /v1/chat/sessions` - no user_id in creation
  - [ ] Update `GET /v1/chat/sessions/{session_id}/messages`
  - [ ] Update `POST /v1/chat/sessions/{session_id}/messages`
  - [ ] **Verify**: No Firestore queries remain

### Update Settings Router (New)

- [ ] Create `backend/routers/settings.py`
  - [ ] `GET /v1/settings` - returns all settings
  - [ ] `GET /v1/settings/{key}` - returns single setting
  - [ ] `PUT /v1/settings/{key}` - updates single setting
  - [ ] No authentication required

### Remove Subscription/Payment Features

- [ ] Delete `backend/routers/payment.py`
- [ ] Delete `backend/routers/auth.py`
- [ ] Delete `backend/utils/subscription.py`
- [ ] Delete `backend/database/auth.py`
- [ ] Edit all files using `has_transcription_credits()` - **remove usage checks**
- [ ] Edit all files using `get_user_valid_subscription()` - **remove calls**

### Update File Storage

- [ ] Edit `backend/utils/storage.py` (or create if doesn't exist)
  - [ ] Remove user_id from file paths
  - [ ] Old: `recordings/{uid}/{conversation_id}/audio.wav`
  - [ ] New: `recordings/{conversation_id}/audio.wav`
  - [ ] Support `STORAGE_TYPE=local` (local filesystem)
  - [ ] Support `STORAGE_TYPE=s3` (S3-compatible storage)

### Integration Tests

- [ ] Create `backend/tests/integration/test_api.py`
  - [ ] Test `GET /v1/conversations` returns data
  - [ ] Test `POST /v1/conversations` creates conversation
  - [ ] Test `GET /v1/memories` returns data
  - [ ] Test `POST /v1/memories` creates memory
  - [ ] Test `GET /v1/people` returns data
  - [ ] Test `POST /v1/people` creates person
  - [ ] **Verify**: No authentication required for any endpoint
  - [ ] **Verify**: No 401 Unauthorized errors

---

## Phase 3: Migration Tools

### Firestore Export Tool

- [ ] Create `backend/tools/export_firestore.py`
  - [ ] Accept `--uid` parameter (source user ID)
  - [ ] Accept `--output` parameter (JSON file path)
  - [ ] Export conversations from `users/{uid}/conversations`
  - [ ] Export memories from `users/{uid}/memories`
  - [ ] Export people from `users/{uid}/people`
  - [ ] Export chat sessions from `users/{uid}/chat_sessions`
  - [ ] Export messages from `users/{uid}/messages`
  - [ ] Export settings (language, preferences)
  - [ ] Download audio files from GCS (optional)
  - [ ] Write all data to JSON file

- [ ] Test export tool
  - [ ] Test with real Firestore data
  - [ ] Verify JSON structure is valid
  - [ ] Verify all data exported

### SQL Import Tool

- [ ] Create `backend/tools/import_sql.py`
  - [ ] Accept `--input` parameter (JSON file path)
  - [ ] Accept `--database-type` parameter (sqlite or postgresql)
  - [ ] Accept `--database-path` or `--database-url`
  - [ ] Parse JSON file
  - [ ] Insert conversations into SQL database
  - [ ] Insert memories into SQL database
  - [ ] Insert people into SQL database
  - [ ] Insert chat sessions and messages
  - [ ] Insert settings
  - [ ] Handle ID conflicts (skip or overwrite)
  - [ ] Upload audio files to new storage location

- [ ] Test import tool
  - [ ] Test with exported JSON
  - [ ] Verify all data imported correctly
  - [ ] Verify no user_id fields in database

### Migration Tests

- [ ] Create `backend/tests/test_migration.py`
  - [ ] Mock Firestore data
  - [ ] Export to JSON
  - [ ] Import to SQLite
  - [ ] Verify data integrity
  - [ ] Verify API returns migrated data

### Migration Documentation

- [ ] Create `backend/tools/README.md`
  - [ ] Document export process
  - [ ] Document import process
  - [ ] Provide example commands
  - [ ] Document troubleshooting

---

## Phase 4: Mobile App Updates

### Remove Firebase Dependencies

- [ ] Edit `app/pubspec.yaml`
  - [ ] Remove `firebase_core`
  - [ ] Remove `firebase_auth`
  - [ ] Remove `cloud_firestore`
  - [ ] Remove `firebase_messaging` (optional: keep for local notifications)
  - [ ] Remove `google_sign_in`
  - [ ] Remove `sign_in_with_apple`
  - [ ] Run `flutter pub get`

### Delete Authentication Files

- [ ] Delete `app/lib/services/auth_service.dart`
- [ ] Delete `app/lib/providers/auth_provider.dart`
- [ ] Delete `app/lib/pages/auth/` (entire directory)
  - [ ] Delete login screen
  - [ ] Delete sign-up screen
  - [ ] Delete OAuth callback screens

### Delete Subscription Files

- [ ] Delete `app/lib/providers/usage_provider.dart`
- [ ] Delete `app/lib/pages/settings/subscription_page.dart`
- [ ] Delete `app/lib/widgets/out_of_credits_banner.dart` (if exists)

### Update Main App Entry

- [ ] Edit `app/lib/main.dart`
  - [ ] Remove Firebase initialization (`Firebase.initializeApp()`)
  - [ ] Remove `AuthProvider` from provider tree
  - [ ] Remove `UsageProvider` from provider tree
  - [ ] Remove auth state listener
  - [ ] Update initial route to main screen (skip login)

### Add Backend Configuration

- [ ] Create `app/lib/config/backend_config.dart`
  - [ ] `BackendConfig` class with `baseUrl` property
  - [ ] Read from environment variable or `.env` file
  - [ ] Default: `http://localhost:8000`
  - [ ] Validate URL format

- [ ] Create `app/.env.example`
  ```
  API_BASE_URL=http://192.168.1.100:8000
  ```

### Update API Client

- [ ] Edit `app/lib/services/api_client.dart` (or similar)
  - [ ] Remove `Authorization` header from all requests
  - [ ] Remove token refresh logic
  - [ ] Use `BackendConfig.baseUrl` for base URL
  - [ ] **Verify**: No Firebase auth code remains

### Update Conversation Provider

- [ ] Edit `app/lib/providers/conversation_provider.dart`
  - [ ] Remove user-scoped queries
  - [ ] Call `GET /v1/conversations` (no auth)
  - [ ] Call `POST /v1/conversations` (no user_id)

### Update Memory Provider

- [ ] Edit `app/lib/providers/memory_provider.dart`
  - [ ] Remove user-scoped queries
  - [ ] Call `GET /v1/memories` (no auth)
  - [ ] Call `POST /v1/memories` (no user_id)

### Update People Provider

- [ ] Edit `app/lib/providers/people_provider.dart`
  - [ ] Remove user-scoped queries
  - [ ] Call `GET /v1/people` (no auth)
  - [ ] Call `POST /v1/people` (no user_id)

### Update Chat Provider

- [ ] Edit `app/lib/providers/chat_provider.dart`
  - [ ] Remove user-scoped queries
  - [ ] Call `GET /v1/chat/sessions` (no auth)
  - [ ] Call `POST /v1/chat/sessions` (no user_id)

### Update Settings UI

- [ ] Edit `app/lib/pages/settings/settings_page.dart`
  - [ ] Remove "Account" section
  - [ ] Remove "Subscription" menu item
  - [ ] Add "Backend URL" configuration field
  - [ ] Add "Export Data" button (for migration)

### App Tests

- [ ] Create `app/test/providers/` tests
  - [ ] Test conversation provider (no auth)
  - [ ] Test memory provider (no auth)
  - [ ] Test people provider (no auth)
  - [ ] Test chat provider (no auth)

- [ ] Create `app/test/integration/` tests
  - [ ] Test full conversation flow (record → transcribe → save)
  - [ ] Test full memory flow (create → retrieve → search)
  - [ ] Test full chat flow (send message → receive response)

---

## Phase 5: Documentation

### Deployment Documentation

- [ ] Create `docs/DEPLOYMENT_SINGLE_USER.md`
  - [ ] Hardware requirements
  - [ ] Software requirements (Python, SQLite/PostgreSQL)
  - [ ] Installation steps
  - [ ] Environment variables configuration
  - [ ] Database setup (SQLite auto-created, PostgreSQL manual)
  - [ ] File storage configuration
  - [ ] Security recommendations (firewall, VPN)
  - [ ] Backup procedures

### Migration Documentation

- [ ] Create `docs/MIGRATION_GUIDE.md`
  - [ ] Prerequisites (Firestore access, Firebase credentials)
  - [ ] Step-by-step export process
  - [ ] Step-by-step import process
  - [ ] Troubleshooting common issues
  - [ ] Rollback procedure

### API Documentation

- [ ] Update `docs/API.md`
  - [ ] Mark removed endpoints (auth, payment, subscription)
  - [ ] Update all endpoint examples (remove Authorization headers)
  - [ ] Update response examples (remove subscription fields)

### README Updates

- [ ] Update `README.md`
  - [ ] Add "Single-User Mode" section
  - [ ] Link to deployment documentation
  - [ ] Link to migration guide
  - [ ] Clarify security model

---

## Phase 6: Testing & Validation

### End-to-End Tests

- [ ] Fresh installation test
  - [ ] Install backend from scratch
  - [ ] Configure SQLite database
  - [ ] Start backend server
  - [ ] Verify no Firebase errors
  - [ ] Install mobile app
  - [ ] Configure backend URL
  - [ ] Launch app (no login screen)
  - [ ] Record conversation
  - [ ] Verify transcription works
  - [ ] Create memory
  - [ ] Start chat session

- [ ] Migration test
  - [ ] Export data from multi-user Firestore
  - [ ] Install single-user backend
  - [ ] Import data
  - [ ] Verify all conversations migrated
  - [ ] Verify all memories migrated
  - [ ] Verify all people migrated
  - [ ] Verify all chat sessions migrated

### Performance Tests

- [ ] Database performance
  - [ ] Test with 1,000 conversations
  - [ ] Test with 10,000 memories
  - [ ] Test query performance
  - [ ] Verify acceptable latency (<500ms for list endpoints)

### Security Tests

- [ ] Verify no authentication bypass vulnerabilities
- [ ] Test SQL injection protection (parameterized queries)
- [ ] Test XSS protection (output encoding)
- [ ] Test file upload restrictions

---

## Phase 7: Release Preparation

### Version Control

- [ ] Create `single-user` branch (or similar)
- [ ] Commit all changes
- [ ] Tag release (e.g., `v1.0.0-single-user`)

### Build Artifacts

- [ ] Build backend Docker image (optional)
  - [ ] Dockerfile with SQLite support
  - [ ] Dockerfile with PostgreSQL support
  - [ ] Push to registry

- [ ] Build mobile app
  - [ ] Android APK: `flutter build apk --release`
  - [ ] iOS IPA: `flutter build ios --release` (optional)

### Release Notes

- [ ] Create `RELEASE_NOTES.md`
  - [ ] List removed features (auth, subscriptions, usage limits)
  - [ ] List new features (SQLite support, migration tools)
  - [ ] Breaking changes
  - [ ] Migration instructions link

### Deployment Checklist

- [ ] Test deployment on clean Linux VM
- [ ] Test deployment on clean Windows machine
- [ ] Test deployment on macOS (optional)
- [ ] Verify backup/restore procedures
- [ ] Verify migration from multi-user works

---

## Completion Criteria

- [ ] **All backend unit tests pass** (≥80% coverage)
- [ ] **All backend integration tests pass**
- [ ] **All mobile app tests pass**
- [ ] **Migration tools tested with real Firestore data**
- [ ] **End-to-end test passes (fresh install)**
- [ ] **End-to-end test passes (migration)**
- [ ] **Documentation complete and reviewed**
- [ ] **No Firebase dependencies remain** (verified with `grep -r "firebase" backend/ app/`)
- [ ] **No Stripe dependencies remain** (verified with `grep -r "stripe" backend/ app/`)
- [ ] **No authentication code remains** (verified with `grep -r "get_current_user_uid" backend/`)
- [ ] **Security review completed**
- [ ] **Performance benchmarks met**

---

## Rollback Plan (If Needed)

If critical issues are found post-deployment:

1. **Stop single-user backend**
2. **Restore multi-user backend deployment**
3. **Export data from single-user database** using reverse migration tool
4. **Import data back into Firestore**
5. **Reconfigure mobile app** with Firebase credentials
6. **Investigate and fix issues** before re-attempting

---

**Last Updated**: 2026-01-01
**Status**: Not Started
