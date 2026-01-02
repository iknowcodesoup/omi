# Test Specification: Single-User Transformation

> Part of [Single-User Transformation](README.md)
> **TDD Enforcement**: All scenarios must have test cases BEFORE implementation

---

## Overview

This document defines all test scenarios for the single-user transformation. Every scenario from [DESIGN.md](DESIGN.md) MUST have corresponding test cases written BEFORE implementation begins.

---

## Test Pyramid

```
        /\
       /  \      E2E Tests (Few)
      /----\     - Full user journeys
     /      \    - Migration flows
    /--------\
   /          \  Integration Tests (Some)
  /------------\ - API + Database
 /              \- Component interactions
/----------------\
 Unit Tests (Many)
 - Business logic
 - Repositories
 - Utilities
```

**Ratio**: 70% Unit, 20% Integration, 10% E2E

---

## Backend Tests

### 1. Database Repository Tests

#### 1.1 ConversationRepository Tests

**File**: `backend/tests/test_repositories.py`

```python
import pytest
from datetime import datetime
from backend.database.repositories.conversation_repository import ConversationRepository
from backend.database.models import Conversation

class TestConversationRepository:
    """Test ConversationRepository CRUD operations without user_id scoping."""

    def test_list_conversations_empty(self, test_db):
        """GIVEN an empty database
        WHEN listing conversations
        THEN return empty list"""
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()
        assert conversations == []

    def test_list_conversations_returns_all(self, test_db):
        """GIVEN multiple conversations in database
        WHEN listing conversations
        THEN return ALL conversations (no user filtering)"""
        repo = ConversationRepository(test_db)

        # Create test data
        conv1 = Conversation(id="conv-1", created_at=datetime(2026, 1, 1, 10, 0))
        conv2 = Conversation(id="conv-2", created_at=datetime(2026, 1, 1, 11, 0))
        test_db.add_all([conv1, conv2])
        test_db.commit()

        # Test
        conversations = repo.list_conversations()
        assert len(conversations) == 2
        assert conversations[0].id == "conv-1"
        assert conversations[1].id == "conv-2"

    def test_get_conversation_by_id(self, test_db):
        """GIVEN a conversation exists
        WHEN getting by ID
        THEN return the conversation"""
        repo = ConversationRepository(test_db)

        conv = Conversation(id="conv-1", created_at=datetime(2026, 1, 1, 10, 0))
        test_db.add(conv)
        test_db.commit()

        result = repo.get_conversation("conv-1")
        assert result is not None
        assert result.id == "conv-1"

    def test_get_conversation_not_found(self, test_db):
        """GIVEN conversation does not exist
        WHEN getting by ID
        THEN return None"""
        repo = ConversationRepository(test_db)
        result = repo.get_conversation("nonexistent")
        assert result is None

    def test_create_conversation(self, test_db):
        """GIVEN conversation data
        WHEN creating conversation
        THEN conversation is persisted without user_id"""
        repo = ConversationRepository(test_db)

        data = {
            "id": "conv-1",
            "created_at": datetime(2026, 1, 1, 10, 0),
            "transcript_segments": [],
            "processing_status": "pending"
        }

        conversation = repo.create_conversation(data)
        assert conversation.id == "conv-1"
        assert conversation.processing_status == "pending"

        # Verify persisted
        fetched = repo.get_conversation("conv-1")
        assert fetched is not None

    def test_delete_conversation(self, test_db):
        """GIVEN a conversation exists
        WHEN deleting
        THEN conversation is removed from database"""
        repo = ConversationRepository(test_db)

        conv = Conversation(id="conv-1", created_at=datetime(2026, 1, 1, 10, 0))
        test_db.add(conv)
        test_db.commit()

        repo.delete_conversation("conv-1")

        result = repo.get_conversation("conv-1")
        assert result is None
```

**REPEAT** for MemoryRepository, PeopleRepository, ChatRepository, SettingsRepository

---

### 2. API Integration Tests

#### 2.1 Conversations API Tests

**File**: `backend/tests/integration/test_conversations_api.py`

```python
import pytest
from fastapi.testclient import TestClient
from datetime import datetime

class TestConversationsAPI:
    """Test Conversations API without authentication."""

    def test_list_conversations_no_auth_required(self, client: TestClient, test_db):
        """GIVEN backend in single-user mode
        WHEN requesting conversations WITHOUT auth header
        THEN return 200 OK with conversations"""
        response = client.get("/v1/conversations")

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_conversations_ignores_auth_header(self, client: TestClient, test_db):
        """GIVEN backend in single-user mode
        WHEN requesting conversations WITH auth header
        THEN auth header is IGNORED (no 401 error)"""
        response = client.get(
            "/v1/conversations",
            headers={"Authorization": "Bearer fake-token"}
        )

        assert response.status_code == 200  # Should NOT return 401

    def test_create_conversation_no_user_id(self, client: TestClient, test_db):
        """GIVEN conversation data WITHOUT user_id
        WHEN creating conversation
        THEN conversation is created successfully"""
        data = {
            "transcript_segments": [],
            "processing_status": "pending"
        }

        response = client.post("/v1/conversations", json=data)

        assert response.status_code == 201
        assert "id" in response.json()
        assert "user_id" not in response.json()  # Verify no user_id in response

    def test_get_conversation_by_id(self, client: TestClient, test_db, sample_conversation):
        """GIVEN a conversation exists
        WHEN requesting by ID
        THEN return the conversation"""
        response = client.get(f"/v1/conversations/{sample_conversation.id}")

        assert response.status_code == 200
        assert response.json()["id"] == sample_conversation.id

    def test_delete_conversation(self, client: TestClient, test_db, sample_conversation):
        """GIVEN a conversation exists
        WHEN deleting
        THEN conversation is removed"""
        response = client.delete(f"/v1/conversations/{sample_conversation.id}")

        assert response.status_code == 204

        # Verify deleted
        get_response = client.get(f"/v1/conversations/{sample_conversation.id}")
        assert get_response.status_code == 404
```

**REPEAT** for memories, people, chat APIs

---

### 3. Migration Tests

#### 3.1 Firestore Export Tests

**File**: `backend/tests/test_migration_export.py`

```python
import pytest
from unittest.mock import Mock, patch
from backend.tools.export_firestore import FirestoreExporter

class TestFirestoreExport:
    """Test exporting data from Firestore to JSON."""

    @patch('backend.tools.export_firestore.firestore')
    def test_export_conversations(self, mock_firestore):
        """GIVEN conversations in Firestore
        WHEN exporting
        THEN all conversations exported to JSON"""
        # Mock Firestore data
        mock_docs = [
            Mock(id="conv-1", to_dict=lambda: {"created_at": "2026-01-01T10:00:00Z"}),
            Mock(id="conv-2", to_dict=lambda: {"created_at": "2026-01-01T11:00:00Z"}),
        ]
        mock_firestore.collection.return_value.stream.return_value = mock_docs

        exporter = FirestoreExporter(mock_firestore)
        conversations = exporter.export_conversations(uid="test-user")

        assert len(conversations) == 2
        assert conversations[0]["id"] == "conv-1"
        assert conversations[1]["id"] == "conv-2"

    @patch('backend.tools.export_firestore.firestore')
    def test_export_memories(self, mock_firestore):
        """GIVEN memories in Firestore
        WHEN exporting
        THEN all memories exported to JSON"""
        mock_docs = [
            Mock(id="mem-1", to_dict=lambda: {"category": "fact"}),
            Mock(id="mem-2", to_dict=lambda: {"category": "preference"}),
        ]
        mock_firestore.collection.return_value.stream.return_value = mock_docs

        exporter = FirestoreExporter(mock_firestore)
        memories = exporter.export_memories(uid="test-user")

        assert len(memories) == 2

    def test_export_all(self, mock_firestore):
        """GIVEN user data in Firestore
        WHEN exporting all data
        THEN JSON contains all entities"""
        exporter = FirestoreExporter(mock_firestore)
        data = exporter.export_all(uid="test-user")

        assert "conversations" in data
        assert "memories" in data
        assert "people" in data
        assert "chat_sessions" in data
        assert "settings" in data
```

#### 3.2 SQL Import Tests

**File**: `backend/tests/test_migration_import.py`

```python
import pytest
from backend.tools.import_sql import SQLImporter
from backend.database.repositories.conversation_repository import ConversationRepository

class TestSQLImport:
    """Test importing data from JSON to SQLite/PostgreSQL."""

    def test_import_conversations(self, test_db):
        """GIVEN exported conversation JSON data
        WHEN importing to SQL database
        THEN conversations are inserted without user_id"""
        json_data = [
            {
                "id": "conv-1",
                "created_at": "2026-01-01T10:00:00Z",
                "transcript_segments": [],
                "processing_status": "completed"
            },
            {
                "id": "conv-2",
                "created_at": "2026-01-01T11:00:00Z",
                "transcript_segments": [],
                "processing_status": "pending"
            }
        ]

        importer = SQLImporter(test_db)
        importer.import_conversations(json_data)

        # Verify imported
        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()
        assert len(conversations) == 2
        assert conversations[0].id == "conv-1"

    def test_import_memories(self, test_db):
        """GIVEN exported memory JSON data
        WHEN importing to SQL database
        THEN memories are inserted without user_id"""
        json_data = [
            {"id": "mem-1", "category": "fact", "structured_data": {}},
            {"id": "mem-2", "category": "preference", "structured_data": {}},
        ]

        importer = SQLImporter(test_db)
        importer.import_memories(json_data)

        # Verify imported
        from backend.database.repositories.memory_repository import MemoryRepository
        repo = MemoryRepository(test_db)
        memories = repo.list_memories()
        assert len(memories) == 2

    def test_import_handles_duplicate_ids(self, test_db):
        """GIVEN conversation already exists
        WHEN importing conversation with same ID
        THEN skip or overwrite based on config"""
        # Create existing conversation
        repo = ConversationRepository(test_db)
        repo.create_conversation({"id": "conv-1", "created_at": "2026-01-01T10:00:00Z"})

        # Import duplicate
        json_data = [{"id": "conv-1", "created_at": "2026-01-01T11:00:00Z"}]
        importer = SQLImporter(test_db, on_conflict="skip")
        importer.import_conversations(json_data)

        # Verify not overwritten
        conv = repo.get_conversation("conv-1")
        assert conv.created_at.hour == 10  # Original time preserved
```

#### 3.3 End-to-End Migration Test

**File**: `backend/tests/test_migration_e2e.py`

```python
class TestMigrationE2E:
    """Test complete migration flow: Firestore → JSON → SQL."""

    @patch('backend.tools.export_firestore.firestore')
    def test_full_migration_preserves_data(self, mock_firestore, test_db):
        """GIVEN user data in Firestore
        WHEN exporting and importing
        THEN all data is preserved in SQL database"""
        # Setup mock Firestore with test data
        setup_mock_firestore_data(mock_firestore, uid="test-user")

        # Export
        exporter = FirestoreExporter(mock_firestore)
        exported_data = exporter.export_all(uid="test-user")

        # Import
        importer = SQLImporter(test_db)
        importer.import_all(exported_data)

        # Verify data integrity
        verify_conversations_match(exported_data["conversations"], test_db)
        verify_memories_match(exported_data["memories"], test_db)
        verify_people_match(exported_data["people"], test_db)

    def test_migration_with_large_dataset(self, mock_firestore, test_db):
        """GIVEN 1000 conversations in Firestore
        WHEN migrating
        THEN all conversations imported successfully"""
        setup_mock_firestore_data(mock_firestore, uid="test-user", num_conversations=1000)

        exporter = FirestoreExporter(mock_firestore)
        exported_data = exporter.export_all(uid="test-user")

        importer = SQLImporter(test_db)
        importer.import_all(exported_data)

        repo = ConversationRepository(test_db)
        conversations = repo.list_conversations()
        assert len(conversations) == 1000
```

---

### 4. Security Tests

#### 4.1 No Authentication Required

**File**: `backend/tests/security/test_no_auth.py`

```python
class TestNoAuthenticationRequired:
    """Verify authentication is completely removed."""

    def test_all_endpoints_accessible_without_auth(self, client):
        """GIVEN single-user backend
        WHEN accessing any endpoint WITHOUT auth
        THEN all endpoints return data (no 401 errors)"""
        endpoints = [
            "/v1/conversations",
            "/v1/memories",
            "/v1/people",
            "/v1/chat/sessions",
            "/v1/settings"
        ]

        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code != 401, f"{endpoint} returned 401 Unauthorized"

    def test_no_firebase_dependency(self):
        """GIVEN backend code
        WHEN searching for Firebase imports
        THEN no Firebase code exists"""
        import subprocess
        result = subprocess.run(
            ["grep", "-r", "firebase", "backend/"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1, "Found Firebase imports in backend code"
```

#### 4.2 SQL Injection Protection

**File**: `backend/tests/security/test_sql_injection.py`

```python
class TestSQLInjectionProtection:
    """Verify SQL injection attacks are prevented."""

    def test_list_conversations_sql_injection(self, client, test_db):
        """GIVEN malicious SQL in filter parameter
        WHEN listing conversations
        THEN SQL injection is prevented"""
        # Attempt SQL injection
        response = client.get("/v1/conversations?filter=' OR '1'='1")

        # Should NOT return all conversations or crash
        assert response.status_code in [200, 400]  # 400 if validation rejects
        # If 200, verify parameterized query was used (limited results)

    def test_get_conversation_sql_injection(self, client, test_db):
        """GIVEN malicious SQL in conversation ID
        WHEN getting conversation
        THEN SQL injection is prevented"""
        response = client.get("/v1/conversations/'; DROP TABLE conversations; --")

        assert response.status_code == 404  # Should not find, should not crash
```

---

## Mobile App Tests

### 5. Unit Tests (Providers)

#### 5.1 ConversationProvider Tests

**File**: `app/test/providers/conversation_provider_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';

void main() {
  group('ConversationProvider (Single-User)', () {
    late MockApiClient mockApiClient;
    late ConversationProvider provider;

    setUp(() {
      mockApiClient = MockApiClient();
      provider = ConversationProvider(mockApiClient);
    });

    test('fetchConversations calls API without user_id', () async {
      // Given
      when(mockApiClient.get('/v1/conversations'))
          .thenAnswer((_) async => [
            {'id': 'conv-1', 'created_at': '2026-01-01T10:00:00Z'},
            {'id': 'conv-2', 'created_at': '2026-01-01T11:00:00Z'},
          ]);

      // When
      await provider.fetchConversations();

      // Then
      expect(provider.conversations.length, 2);
      verify(mockApiClient.get('/v1/conversations')).called(1);
      verifyNever(mockApiClient.get(argThat(contains('user_id'))));
    });

    test('createConversation does not send user_id', () async {
      // Given
      when(mockApiClient.post('/v1/conversations', any))
          .thenAnswer((_) async => {'id': 'conv-1'});

      // When
      await provider.createConversation({});

      // Then
      final captured = verify(
        mockApiClient.post('/v1/conversations', captureAny)
      ).captured.single;

      expect(captured, isNot(contains('user_id')));
    });
  });
}
```

**REPEAT** for MemoryProvider, PeopleProvider, ChatProvider

---

### 6. Widget Tests

#### 6.1 Main App Test

**File**: `app/test/main_test.dart`

```dart
void main() {
  testWidgets('App starts without authentication', (tester) async {
    // Given
    await tester.pumpWidget(MyApp());
    await tester.pumpAndSettle();

    // Then
    expect(find.byType(LoginScreen), findsNothing);
    expect(find.byType(HomeScreen), findsOneWidget);
  });

  testWidgets('App does not initialize Firebase', (tester) async {
    // This test verifies Firebase.initializeApp() is NOT called
    // If Firebase is still initialized, this test will throw an error
    // about missing google-services.json

    await tester.pumpWidget(MyApp());
    await tester.pumpAndSettle();

    // If we reach here, Firebase was not initialized
    expect(find.byType(HomeScreen), findsOneWidget);
  });
}
```

#### 6.2 Settings Screen Test

**File**: `app/test/pages/settings_test.dart`

```dart
void main() {
  testWidgets('Settings screen does not show subscription section', (tester) async {
    await tester.pumpWidget(MaterialApp(home: SettingsScreen()));
    await tester.pumpAndSettle();

    expect(find.text('Subscription'), findsNothing);
    expect(find.text('Account'), findsNothing);
    expect(find.text('Backend URL'), findsOneWidget);
  });
}
```

---

### 7. Integration Tests

#### 7.1 API Client Test

**File**: `app/test/integration/api_client_test.dart`

```dart
void main() {
  group('ApiClient (No Auth)', () {
    late ApiClient client;

    setUp(() {
      client = ApiClient(baseUrl: 'http://localhost:8000');
    });

    test('API requests do not include Authorization header', () async {
      // This test requires a running backend or mock server

      final request = await client.buildRequest('GET', '/v1/conversations');

      expect(request.headers['Authorization'], isNull);
      expect(request.headers['Bearer'], isNull);
    });
  });
}
```

---

## End-to-End Tests

### 8. E2E Scenarios

#### 8.1 Fresh Install Flow

**File**: `e2e_tests/test_fresh_install.py` (or Selenium/Appium)

```gherkin
Feature: Fresh Install (Single-User)

  Scenario: User installs app and starts recording immediately
    Given the user has installed Omi for the first time
    And the backend is running in single-user mode
    When the user launches the app
    Then the app shows the home screen (no login)
    And the record button is visible
    When the user taps the record button
    And speaks "This is a test recording"
    And stops recording
    Then the conversation appears in the list
    And the transcription shows "This is a test recording"
```

**Test Implementation**:
```python
def test_fresh_install_flow():
    """E2E test for fresh installation."""
    # Clear app data (simulate fresh install)
    clear_app_data()

    # Launch app
    app = launch_app()

    # Verify no login screen
    assert not app.find_element("LoginScreen")

    # Verify home screen visible
    assert app.find_element("HomeScreen")

    # Record conversation
    app.tap("RecordButton")
    time.sleep(5)  # Record for 5 seconds
    app.tap("StopButton")

    # Verify conversation created
    conversations = app.find_elements("ConversationListItem")
    assert len(conversations) >= 1
```

#### 8.2 Migration Flow

**File**: `e2e_tests/test_migration_flow.py`

```gherkin
Feature: Data Migration

  Scenario: User migrates from multi-user to single-user
    Given the user has 100 conversations in Firestore
    And the user has 50 memories in Firestore
    When the user runs the export tool
    Then a JSON file is created with all data
    When the user installs the single-user backend
    And runs the import tool with the JSON file
    Then all 100 conversations are in the SQL database
    And all 50 memories are in the SQL database
    When the user launches the app
    Then all conversations appear in the list
    And all memories are searchable
```

#### 8.3 Unlimited Usage Flow

**File**: `e2e_tests/test_unlimited_usage.py`

```gherkin
Feature: Unlimited Usage

  Scenario: User creates unlimited conversations
    Given the user has already created 10,000 conversations
    When the user creates a new conversation
    Then the conversation is created successfully
    And no "out of credits" error appears
    And no usage limit warning appears
```

---

## Test Fixtures

### Backend Fixtures

**File**: `backend/tests/conftest.py`

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.models import Base

@pytest.fixture
def test_db():
    """Create in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    yield session
    session.close()

@pytest.fixture
def client(test_db):
    """Create FastAPI test client."""
    app.dependency_overrides[get_db] = lambda: test_db
    with TestClient(app) as client:
        yield client

@pytest.fixture
def sample_conversation(test_db):
    """Create a sample conversation for testing."""
    from backend.database.models import Conversation
    from datetime import datetime

    conv = Conversation(
        id="test-conv-1",
        created_at=datetime(2026, 1, 1, 10, 0, 0),
        transcript_segments=[],
        processing_status="completed"
    )
    test_db.add(conv)
    test_db.commit()
    return conv
```

### Mobile Fixtures

**File**: `app/test/test_helpers.dart`

```dart
class MockApiClient extends Mock implements ApiClient {}

ConversationProvider createTestConversationProvider() {
  final mockClient = MockApiClient();
  return ConversationProvider(mockClient);
}
```

---

## Performance Benchmarks

### Backend Performance Tests

**File**: `backend/tests/performance/test_benchmarks.py`

```python
import pytest
import time

class TestPerformance:
    """Verify performance requirements are met."""

    def test_list_1000_conversations_under_500ms(self, client, test_db):
        """GIVEN 1,000 conversations in database
        WHEN listing conversations
        THEN response time < 500ms"""
        # Setup: Create 1000 conversations
        create_test_conversations(test_db, count=1000)

        # Test
        start = time.time()
        response = client.get("/v1/conversations")
        duration = (time.time() - start) * 1000  # Convert to ms

        assert response.status_code == 200
        assert duration < 500, f"Response took {duration}ms (expected < 500ms)"

    def test_full_text_search_under_2s(self, client, test_db):
        """GIVEN 10,000 memories
        WHEN searching
        THEN response time < 2s"""
        create_test_memories(test_db, count=10000)

        start = time.time()
        response = client.get("/v1/memories?search=test")
        duration = (time.time() - start) * 1000

        assert duration < 2000, f"Search took {duration}ms (expected < 2s)"
```

---

## Test Execution

### Running All Tests

**Backend**:
```bash
# Run all tests
pytest backend/tests/

# Run with coverage
pytest backend/tests/ --cov=backend --cov-report=html

# Run specific test file
pytest backend/tests/test_repositories.py

# Run specific test
pytest backend/tests/test_repositories.py::TestConversationRepository::test_list_conversations_empty
```

**Mobile**:
```bash
# Run all tests
flutter test

# Run with coverage
flutter test --coverage

# Run specific test file
flutter test test/providers/conversation_provider_test.dart
```

**E2E**:
```bash
# Run E2E tests (requires running backend)
pytest e2e_tests/
```

---

## Continuous Integration

### CI Pipeline

```yaml
# .github/workflows/test.yml
name: Test Single-User Transformation

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: pip install -r backend/requirements.txt
      - name: Run tests
        run: pytest backend/tests/ --cov=backend --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2

  mobile-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Flutter
        uses: subosito/flutter-action@v2
        with:
          flutter-version: '3.16.0'
      - name: Install dependencies
        run: flutter pub get
        working-directory: ./app
      - name: Run tests
        run: flutter test --coverage
        working-directory: ./app

  e2e-tests:
    runs-on: ubuntu-latest
    needs: [backend-tests, mobile-tests]
    steps:
      - uses: actions/checkout@v2
      - name: Start backend
        run: |
          cd backend
          uvicorn main:app --host 0.0.0.0 --port 8000 &
      - name: Run E2E tests
        run: pytest e2e_tests/
```

---

## Success Criteria

All tests MUST pass before merging:

- [ ] All backend unit tests pass (≥80% coverage)
- [ ] All backend integration tests pass
- [ ] All migration tests pass
- [ ] All mobile unit tests pass
- [ ] All mobile widget tests pass
- [ ] All E2E tests pass
- [ ] All performance benchmarks met
- [ ] All security tests pass
- [ ] No flaky tests (tests pass consistently)

---

**Document Status**: Draft
**Last Updated**: 2026-01-01
