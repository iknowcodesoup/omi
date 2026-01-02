# Implementation Plan: Single-User Transformation

> Part of [Single-User Transformation](README.md)
> **TDD Enforcement**: This plan defines the Test-Driven Development workflow

---

## Overview

This plan outlines the Test-Driven Development (TDD) approach for transforming Omi from a multi-user SaaS application to a single-user self-hosted application. The implementation follows strict TDD principles: Red → Green → Refactor for every feature.

---

## TDD Workflow

### The Red-Green-Refactor Cycle

Every feature MUST follow this cycle:

```
1. RED: Write a failing test
   ↓
2. GREEN: Write minimal code to pass the test
   ↓
3. REFACTOR: Clean up while keeping tests green
   ↓
4. REPEAT: Next scenario
```

### Rules

1. **NO CODE without a failing test first**
2. **Write the simplest code** that makes the test pass (even hardcoded values are OK initially)
3. **Refactor only when tests are green**
4. **One scenario at a time** - don't skip ahead
5. **Commit after each green test** - enables easy rollback

---

## Scaffolding Phases

Before writing any business logic, create the scaffolding:

### Phase 0: Structure Before Logic

```
1. Create folder structure (empty directories)
2. Define interfaces/abstract classes (no implementations)
3. Create test scaffolding (empty test files)
4. Verify project compiles/builds
```

**Why?** This ensures the project structure is correct before adding complexity.

---

## Implementation Phases

### Phase 1: Backend Database Layer (Week 1-2)

**Goal**: Replace Firestore with SQLite/PostgreSQL using SQLAlchemy ORM.

#### Step 1.1: Database Models (TDD)

**RED**: Write failing test for Conversation model
```python
# backend/tests/test_models.py
def test_conversation_model_creation():
    conversation = Conversation(
        id="test-123",
        created_at=datetime.now(),
        transcript_segments=[],
        processing_status="pending"
    )
    assert conversation.id == "test-123"
    assert conversation.processing_status == "pending"
    # FAILS: Conversation class doesn't exist yet
```

**GREEN**: Create minimal Conversation model
```python
# backend/database/models.py
from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Conversation(Base):
    __tablename__ = 'conversations'
    id = Column(String, primary_key=True)
    created_at = Column(DateTime, nullable=False)
    transcript_segments = Column(JSON, default=[])
    processing_status = Column(String, nullable=True)
```

**REFACTOR**: Add validation, defaults, indexes (while keeping test green)

**REPEAT**: For Memory, Person, ChatSession, Message, Setting models

#### Step 1.2: Repository Interfaces (TDD)

**RED**: Write failing test for ConversationRepository
```python
# backend/tests/test_repositories.py
def test_list_conversations_empty():
    repo = ConversationRepository(test_db_session)
    conversations = repo.list_conversations()
    assert conversations == []
    # FAILS: ConversationRepository doesn't exist
```

**GREEN**: Create minimal repository
```python
# backend/database/repositories/conversation_repository.py
class ConversationRepository:
    def __init__(self, session):
        self.session = session

    def list_conversations(self):
        return []  # Hardcoded initially
```

**REFACTOR**: Implement real query
```python
def list_conversations(self):
    return self.session.query(Conversation).all()
```

**REPEAT**: For all CRUD operations and all repositories

#### Step 1.3: Database Connection (TDD)

**RED**: Write failing test for database engine creation
```python
def test_get_sqlite_engine():
    engine = get_database_engine(database_type="sqlite", database_path=":memory:")
    assert engine is not None
    # FAILS: get_database_engine doesn't exist
```

**GREEN**: Implement minimal engine creation
**REFACTOR**: Add PostgreSQL support, connection pooling, error handling

---

### Phase 2: Backend API Layer (Week 3-4)

**Goal**: Remove authentication, update routers to use new repositories.

#### Step 2.1: Remove Authentication Middleware (TDD)

**RED**: Write failing test for unauthenticated endpoint access
```python
# backend/tests/integration/test_api.py
def test_get_conversations_no_auth():
    response = client.get("/v1/conversations")  # No Authorization header
    assert response.status_code == 200  # Should work without auth
    # FAILS: Returns 401 Unauthorized (auth still required)
```

**GREEN**: Remove auth middleware from main.py
**REFACTOR**: Clean up auth imports, remove unused auth utilities

#### Step 2.2: Update Conversations Router (TDD)

**RED**: Write failing test for listing conversations
```python
def test_list_conversations_returns_all():
    # Setup: Create test conversations in database
    response = client.get("/v1/conversations")
    assert response.status_code == 200
    assert len(response.json()) == 2
    # FAILS: Endpoint still queries Firestore with user_id
```

**GREEN**: Update router to use ConversationRepository
```python
@router.get("/v1/conversations")
async def list_conversations(
    db: Session = Depends(get_db)  # Removed: uid: str = Depends(auth)
):
    repo = ConversationRepository(db)
    conversations = repo.list_conversations()  # No user_id filtering
    return conversations
```

**REFACTOR**: Add pagination, filtering, error handling

**REPEAT**: For memories, people, chat routers

#### Step 2.3: Remove Subscription/Payment Code (TDD)

**RED**: Write test verifying no usage limit checks
```python
def test_create_conversation_no_usage_limits():
    # Create 10,000 conversations (would exceed old limits)
    for i in range(10000):
        response = client.post("/v1/conversations", json={...})
        assert response.status_code == 201  # All succeed
    # FAILS: Usage limit check blocks after N conversations
```

**GREEN**: Remove all `has_transcription_credits()` calls
**REFACTOR**: Delete payment routers, subscription utilities

---

### Phase 3: Migration Tools (Week 5)

**Goal**: Provide tools to export from Firestore and import to SQL.

#### Step 3.1: Firestore Export Tool (TDD)

**RED**: Write failing test for export
```python
def test_export_firestore_conversations():
    # Mock Firestore with test data
    exporter = FirestoreExporter(mock_firestore_client)
    data = exporter.export_conversations(uid="test-user")
    assert len(data) == 5
    assert data[0]["id"] == "conv-1"
    # FAILS: FirestoreExporter doesn't exist
```

**GREEN**: Implement minimal exporter
```python
class FirestoreExporter:
    def export_conversations(self, uid):
        docs = self.firestore.collection(f"users/{uid}/conversations").get()
        return [doc.to_dict() for doc in docs]
```

**REFACTOR**: Add error handling, progress reporting, audio file downloads

#### Step 3.2: SQL Import Tool (TDD)

**RED**: Write failing test for import
```python
def test_import_conversations_to_sqlite():
    importer = SQLImporter(test_db_session)
    json_data = load_test_json("exported_data.json")
    importer.import_conversations(json_data["conversations"])

    repo = ConversationRepository(test_db_session)
    conversations = repo.list_conversations()
    assert len(conversations) == 5
    # FAILS: SQLImporter doesn't exist
```

**GREEN**: Implement minimal importer
**REFACTOR**: Add conflict resolution, validation, rollback on error

#### Step 3.3: End-to-End Migration Test

**RED**: Write failing E2E migration test
```python
def test_full_migration_firestore_to_sqlite():
    # Export from mock Firestore
    exporter = FirestoreExporter(mock_firestore)
    json_data = exporter.export_all(uid="test-user")

    # Import to SQLite
    importer = SQLImporter(test_db_session)
    importer.import_all(json_data)

    # Verify data integrity
    verify_conversations_match(mock_firestore, test_db_session)
    verify_memories_match(mock_firestore, test_db_session)
    # FAILS: Data doesn't match or import incomplete
```

**GREEN**: Fix import/export to ensure data integrity
**REFACTOR**: Add checksums, validation

---

### Phase 4: Mobile App Updates (Week 6-7)

**Goal**: Remove Firebase Auth, update UI to skip authentication.

#### Step 4.1: Remove Firebase Dependencies (TDD)

**RED**: Write failing test for app startup without Firebase
```dart
// app/test/main_test.dart
testWidgets('App starts without Firebase initialization', (tester) async {
  await tester.pumpWidget(MyApp());
  expect(find.byType(HomeScreen), findsOneWidget);
  // FAILS: Firebase.initializeApp() crashes without config
});
```

**GREEN**: Remove Firebase.initializeApp() from main.dart
**REFACTOR**: Remove firebase_core from pubspec.yaml

#### Step 4.2: Remove Authentication Screens (TDD)

**RED**: Write failing test for direct navigation to home
```dart
testWidgets('App navigates directly to home (skips login)', (tester) async {
  await tester.pumpWidget(MyApp());
  await tester.pumpAndSettle();

  expect(find.byType(LoginScreen), findsNothing);
  expect(find.byType(HomeScreen), findsOneWidget);
  // FAILS: Shows LoginScreen first
});
```

**GREEN**: Update main.dart initial route to HomeScreen
**REFACTOR**: Delete login/signup screen files

#### Step 4.3: Update API Client (TDD)

**RED**: Write failing test for API call without auth header
```dart
test('API client does not send Authorization header', () async {
  final client = ApiClient(baseUrl: 'http://localhost:8000');
  final response = await client.get('/v1/conversations');

  expect(response.statusCode, 200);
  expect(response.request?.headers['Authorization'], isNull);
  // FAILS: Still sends Authorization header
});
```

**GREEN**: Remove Authorization header from all requests
**REFACTOR**: Remove token refresh logic, clean up auth state

#### Step 4.4: Update Providers (TDD)

**RED**: Write failing test for ConversationProvider without user_id
```dart
test('ConversationProvider fetches all conversations', () async {
  final provider = ConversationProvider(mockApiClient);
  await provider.fetchConversations();

  expect(provider.conversations.length, 5);
  verify(mockApiClient.get('/v1/conversations')).called(1);
  // FAILS: Still passing user_id parameter
});
```

**GREEN**: Update provider to remove user_id logic
**REFACTOR**: Clean up unused user state

**REPEAT**: For MemoryProvider, PeopleProvider, ChatProvider

---

### Phase 5: Testing & Documentation (Week 8)

#### Step 5.1: End-to-End Testing

**E2E Test Scenarios** (all must pass):

1. **Fresh Install Test**
   ```gherkin
   Given a clean machine with no Omi installation
   When I install the backend and configure SQLite
   And I start the backend server
   And I install the mobile app
   And I configure the backend URL
   And I launch the app
   Then I should see the home screen (no login)
   And I should be able to record a conversation
   And I should see the transcription
   ```

2. **Migration Test**
   ```gherkin
   Given I have data in a multi-user Firestore deployment
   When I run the export tool
   And I install the single-user backend
   And I run the import tool
   And I launch the mobile app
   Then I should see all my migrated conversations
   And I should see all my migrated memories
   ```

3. **Unlimited Usage Test**
   ```gherkin
   Given I have already created 5000 conversations
   When I create a new conversation
   Then it should succeed without usage limit errors
   ```

#### Step 5.2: Performance Testing

**Performance Test Scenarios**:

1. **Database Query Performance**
   - List 1,000 conversations: < 500ms
   - List 10,000 memories with filters: < 1s
   - Full-text search across memories: < 2s

2. **Migration Performance**
   - Export 1,000 conversations from Firestore: < 5 minutes
   - Import 1,000 conversations to SQLite: < 2 minutes

#### Step 5.3: Security Testing

**Security Test Scenarios**:

1. **SQL Injection Protection**
   ```python
   def test_sql_injection_protection():
       response = client.get("/v1/conversations?filter=' OR '1'='1")
       assert response.status_code != 500  # Shouldn't crash
       # Verify parameterized queries used
   ```

2. **No Authentication Bypass** (verify auth truly removed)
   ```python
   def test_no_auth_required_all_endpoints():
       endpoints = ["/v1/conversations", "/v1/memories", "/v1/people", ...]
       for endpoint in endpoints:
           response = client.get(endpoint)  # No auth header
           assert response.status_code != 401
   ```

---

## Contract Testing Requirements

### API Contract Tests (Both Sides)

For every API endpoint, write tests on BOTH client and server:

**Server-side contract test** (backend/tests/contract/):
```python
def test_list_conversations_contract():
    response = client.get("/v1/conversations")
    assert response.status_code == 200
    assert "conversations" in response.json() or isinstance(response.json(), list)
    # Verify response schema matches OpenAPI spec
```

**Client-side contract test** (app/test/contract/):
```dart
test('API client handles conversations list response', () async {
  // Mock server response matching contract
  final mockResponse = {'conversations': [...]};

  final conversations = await apiClient.getConversations();
  expect(conversations, isA<List<Conversation>>());
  // Verify client can parse server response
});
```

---

## Determinism Requirements

### No Flaky Tests

Every test MUST be deterministic:

1. **Use fixed timestamps** in tests (not `DateTime.now()`)
   ```python
   # Bad
   conversation.created_at = datetime.now()

   # Good
   conversation.created_at = datetime(2026, 1, 1, 12, 0, 0)
   ```

2. **Use test databases** (in-memory SQLite, mock Firestore)
   ```python
   @pytest.fixture
   def test_db():
       engine = create_engine("sqlite:///:memory:")
       Base.metadata.create_all(engine)
       return Session(engine)
   ```

3. **Mock external services** (STT, LLM, storage)
   ```python
   @patch('backend.utils.stt.deepgram_client')
   def test_transcription(mock_deepgram):
       mock_deepgram.transcribe.return_value = {"text": "test"}
       # Test is independent of external service
   ```

4. **Clean up after tests** (reset database, clear caches)
   ```python
   @pytest.fixture(autouse=True)
   def cleanup(test_db):
       yield
       test_db.query(Conversation).delete()
       test_db.commit()
   ```

---

## Coverage Expectations

### Minimum Coverage Requirements

- **Business Logic**: ≥ 80% line coverage
- **API Routers**: ≥ 80% line coverage
- **Database Repositories**: ≥ 90% line coverage (critical path)
- **UI Screens**: ≥ 60% widget test coverage (less critical)

### What NOT to Test

- Third-party library code (SQLAlchemy internals, Flutter framework)
- Auto-generated code (Alembic migrations, freezed models)
- Trivial getters/setters (unless they have logic)

### Coverage Tools

**Backend (Python)**:
```bash
pytest --cov=backend --cov-report=html
# View: htmlcov/index.html
```

**Mobile (Flutter)**:
```bash
flutter test --coverage
genhtml coverage/lcov.info -o coverage/html
# View: coverage/html/index.html
```

---

## Commit Strategy

### Commit After Each Green Test

Example commit flow:

1. **RED commit**: "test: add failing test for ConversationRepository.list_conversations"
2. **GREEN commit**: "feat: implement ConversationRepository.list_conversations (minimal)"
3. **REFACTOR commit**: "refactor: add pagination to list_conversations"

**Benefits**:
- Easy to revert if refactoring breaks tests
- Clear history of TDD progression
- Enables bisecting to find bugs

---

## Definition of Done

A feature is DONE when:

- [ ] All scenario tests pass (GREEN)
- [ ] Code coverage meets requirements (≥80% for business logic)
- [ ] Contract tests pass on both client and server
- [ ] Integration tests pass
- [ ] E2E test passes
- [ ] No Firestore/Firebase dependencies remain (verified with grep)
- [ ] No Stripe dependencies remain (verified with grep)
- [ ] No authentication code remains (verified with grep)
- [ ] Documentation updated
- [ ] Code reviewed and approved

---

## Rollback Strategy

If a phase fails or introduces critical bugs:

1. **Identify last green commit** (tests passed)
2. **Revert to that commit**
3. **Analyze failure** (why did tests pass but production failed?)
4. **Add missing test case** (to catch the bug)
5. **Re-implement with better tests**

---

**Document Status**: Draft
**Last Updated**: 2026-01-01
