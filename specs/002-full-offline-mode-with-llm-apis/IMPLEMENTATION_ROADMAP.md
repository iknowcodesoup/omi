# Implementation Roadmap - Spec 002: Full Offline Mode with LLM APIs

**Status**: In Progress
**Started**: 2026-01-05
**Estimated Completion**: TBD

---

## Current State Analysis

### ✅ Already Implemented (from Spec 001)
- **Single-user mode**: Firebase auth removed, no multi-tenant logic
- **Backend v2 API**: SQLite-based backend exists (`backend/main_single_user.py`)
- **Database models**: SQLAlchemy models for conversations, memories, messages, settings
- **Repositories**: Backend has full repository layer with tests
- **LC3 audio codec**: Native Android implementation exists
  - `app/android/app/src/main/kotlin/com/friend/ios/Lc3Decoder.kt`
  - `app/lib/utils/audio/audio_transcoder.dart` (Lc3ToWavTranscoder)
- **Opus codec**: OpusToWavTranscoder implemented
- **Whisper STT**: `whisper_flutter_new` package installed

### 🚧 What Needs to Change

#### Mobile App Architecture
**Current**: Flutter app → Backend API (HTTP) → SQLite database (backend)
**Target**: Flutter app → SQLite database (local) + External LLM APIs

**Key Changes**:
1. Add **Drift** (SQLite for Flutter) - local database in app
2. Replace backend API calls with local database operations
3. Add LLM provider clients (OpenAI, OpenRouter)
4. Implement offline-first UX with network detection

---

## Implementation Plan

### Phase 1: Platform Requirements & Validation

#### 1.1 Android Version Detection
**Status**: Pending
**Package**: `device_info_plus` (already in pubspec.yaml)

**Files to Create**:
- `app/lib/utils/platform/codec_support.dart`
  - `Future<bool> supportsNativeLc3()` - Check Android 13+ (API 33)
  - Cache result to avoid repeated checks

**Tests to Write** (TDD):
- `app/test/utils/platform/codec_support_test.dart`
  - ✅ Returns true on Android 13+
  - ✅ Returns false on Android 12
  - ✅ Returns false on iOS

**Expected Result**:
```dart
final canUseLc3 = await supportsNativeLc3();
if (!canUseLc3) {
  // Show error UI
}
```

#### 1.2 Error Handling for Unsupported Devices
**Status**: Pending

**Files to Modify**:
- `app/lib/pages/onboarding/` - Show platform requirement error
- `app/lib/core/app_shell.dart` - Check on app init

**UI to Create**:
- Error dialog: _"Offline mode requires Android 13 or later. Please upgrade your device or use online mode."_

---

### Phase 2: Local SQLite Database (Biggest Change)

#### 2.1 Add Dependencies
**Status**: Pending

**pubspec.yaml additions**:
```yaml
dependencies:
  drift: ^2.22.0
  sqlite3_flutter_libs: ^0.5.0
  path_provider: ^2.1.5  # Already exists

dev_dependencies:
  drift_dev: ^2.22.0
  build_runner: ^2.4.15  # Already exists
```

#### 2.2 Database Schema Definition
**Status**: Pending

**Files to Create**:
- `app/lib/database/database.dart` - Main Drift database class
- `app/lib/database/tables/conversations.dart` - Conversations table
- `app/lib/database/tables/memories.dart` - Memories table
- `app/lib/database/tables/messages.dart` - Messages table
- `app/lib/database/tables/settings.dart` - Settings table

**Schema** (matches backend SQL models):
```dart
// Conversations table
class Conversations extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  IntColumn get startedAt => integer().nullable()();
  IntColumn get finishedAt => integer().nullable()();
  TextColumn get source => text()();
  TextColumn get language => text().withDefault(const Constant('en'))();
  TextColumn get transcriptSegments => text().nullable()(); // JSON
  TextColumn get geolocation => text().nullable()(); // JSON
  TextColumn get photos => text().nullable()(); // JSON array
  TextColumn get recordingFilePath => text().nullable()();
  TextColumn get status => text().withDefault(const Constant('in_progress'))();

  @override
  Set<Column> get primaryKey => {id};
}

// Memories table
class Memories extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  TextColumn get conversationId => text().nullable()
    .references(Conversations, #id, onDelete: KeyAction.cascade)();
  TextColumn get transcript => text()();
  TextColumn get summary => text().nullable()();
  TextColumn get emoji => text().nullable()();
  TextColumn get category => text().nullable()();
  TextColumn get actionItems => text().nullable()(); // JSON array
  TextColumn get tags => text().nullable()(); // JSON array
  BoolColumn get discarded => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

// Messages table
class Messages extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  TextColumn get conversationId => text().nullable()
    .references(Conversations, #id, onDelete: KeyAction.cascade)();
  TextColumn get text => text()();
  TextColumn get sender => text()(); // 'user' or 'assistant'
  TextColumn get type => text().withDefault(const Constant('text'))();

  @override
  Set<Column> get primaryKey => {id};
}

// Settings table (key-value store)
class Settings extends Table {
  TextColumn get key => text()();
  TextColumn get value => text()();
  IntColumn get updatedAt => integer()();

  @override
  Set<Column> get primaryKey => {key};
}
```

**Build command**:
```bash
flutter pub run build_runner build
```

#### 2.3 Database Repositories
**Status**: Pending

**Files to Create**:
- `app/lib/database/repositories/conversation_repository.dart`
- `app/lib/database/repositories/memory_repository.dart`
- `app/lib/database/repositories/message_repository.dart`
- `app/lib/database/repositories/settings_repository.dart`

**Test Files** (TDD - Write First):
- `app/test/database/repositories/conversation_repository_test.dart`
- `app/test/database/repositories/memory_repository_test.dart`
- `app/test/database/repositories/message_repository_test.dart`
- `app/test/database/repositories/settings_repository_test.dart`

**Example Repository Interface**:
```dart
class ConversationRepository {
  final AppDatabase db;

  ConversationRepository(this.db);

  Future<Conversation> create({required String source}) async {
    final id = Uuid().v4();
    final now = DateTime.now().millisecondsSinceEpoch;

    final companion = ConversationsCompanion.insert(
      id: Value(id),
      createdAt: Value(now),
      source: Value(source),
    );

    await db.into(db.conversations).insert(companion);
    return await getById(id);
  }

  Future<Conversation?> getById(String id) async {
    return await (db.select(db.conversations)..where((t) => t.id.equals(id)))
      .getSingleOrNull();
  }

  Future<List<Conversation>> list({int limit = 50, int offset = 0}) async {
    return await (db.select(db.conversations)
      ..orderBy([(t) => OrderingTerm.desc(t.createdAt)])
      ..limit(limit, offset: offset))
      .get();
  }

  Future<void> update(String id, Map<String, dynamic> updates) async {
    await (db.update(db.conversations)..where((t) => t.id.equals(id)))
      .write(ConversationsCompanion.custom(/* updates */));
  }

  Future<void> delete(String id) async {
    await (db.delete(db.conversations)..where((t) => t.id.equals(id))).go();
  }
}
```

#### 2.4 Memory Search with FTS5
**Status**: Pending

**Files to Modify**:
- `app/lib/database/database.dart` - Add FTS5 virtual table

**Schema Addition**:
```dart
@UseRowClass(MemoryFtsEntry)
class MemoriesFts extends VirtualTable {
  TextColumn get id => text()();
  TextColumn get transcript => text()();
  TextColumn get summary => text()();

  @override
  String get moduleAndArgs => 'fts5(id UNINDEXED, transcript, summary)';
}
```

**Search Function**:
```dart
Future<List<Memory>> searchMemories(String query) async {
  final ftsResults = await db.customSelect(
    'SELECT id FROM memories_fts WHERE memories_fts MATCH ?',
    variables: [Variable.withString(query)],
  ).get();

  final ids = ftsResults.map((row) => row.read<String>('id')).toList();

  return await (db.select(db.memories)
    ..where((t) => t.id.isIn(ids)))
    .get();
}
```

#### 2.5 Migrate Backend API Calls
**Status**: Pending

**Strategy**: Replace HTTP calls with repository calls

**Files to Modify**:
- `app/lib/providers/conversation_provider.dart`
- `app/lib/providers/memories_provider.dart`
- `app/lib/providers/message_provider.dart`

**Before** (current):
```dart
// app/lib/providers/conversation_provider.dart
final conversations = await getConversations(limit: 50, offset: 0);
```

**After** (offline mode):
```dart
// app/lib/providers/conversation_provider.dart
final conversationRepo = ConversationRepository(database);
final conversations = await conversationRepo.list(limit: 50, offset: 0);
```

**Migration Checklist**:
- [ ] `processInProgressConversation()` → `conversationRepo.create()`
- [ ] `getConversations()` → `conversationRepo.list()`
- [ ] `getConversationById()` → `conversationRepo.getById()`
- [ ] `deleteConversationServer()` → `conversationRepo.delete()`
- [ ] `createMemoryServer()` → `memoryRepo.create()`
- [ ] `getMemories()` → `memoryRepo.list()`
- [ ] `deleteMemoryServer()` → `memoryRepo.delete()`
- [ ] `getMessagesServer()` → `messageRepo.list()`
- [ ] `clearChatServer()` → `messageRepo.clear()`

---

### Phase 3: External LLM APIs

#### 3.1 Add Dependencies
**Status**: Pending (http already exists)

**pubspec.yaml additions**:
```yaml
dependencies:
  http: ^1.4.0  # Already exists
  flutter_secure_storage: ^9.2.2
```

#### 3.2 LLM Provider Interface
**Status**: Pending

**Files to Create**:
- `app/lib/services/llm/llm_provider.dart` - Abstract interface
- `app/lib/services/llm/openai_provider.dart` - OpenAI implementation
- `app/lib/services/llm/openrouter_provider.dart` - OpenRouter implementation
- `app/lib/services/llm/api_key_storage.dart` - Secure storage

**Interface**:
```dart
abstract class ILlmProvider {
  Future<String> generateCompletion(
    String prompt, {
    String? systemPrompt,
    int maxTokens = 1000,
    double temperature = 0.7,
  });

  String get providerName;
}
```

#### 3.3 OpenAI Provider
**Status**: Pending

**Test File** (write first):
- `app/test/services/llm/openai_provider_test.dart`

**Implementation**:
```dart
class OpenAIProvider implements ILlmProvider {
  final String apiKey;
  final String model;
  final http.Client httpClient;

  OpenAIProvider({
    required this.apiKey,
    this.model = 'gpt-4o-mini',
    http.Client? httpClient,
  }) : httpClient = httpClient ?? http.Client();

  @override
  Future<String> generateCompletion(
    String prompt, {
    String? systemPrompt,
    int maxTokens = 1000,
    double temperature = 0.7,
  }) async {
    final response = await _callWithRetry(() async {
      return await httpClient.post(
        Uri.parse('https://api.openai.com/v1/chat/completions'),
        headers: {
          'Authorization': 'Bearer $apiKey',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'model': model,
          'messages': [
            if (systemPrompt != null) {'role': 'system', 'content': systemPrompt},
            {'role': 'user', 'content': prompt},
          ],
          'max_tokens': maxTokens,
          'temperature': temperature,
        }),
      );
    });

    final data = jsonDecode(response.body);
    return data['choices'][0]['message']['content'];
  }

  Future<http.Response> _callWithRetry(
    Future<http.Response> Function() request, {
    int maxRetries = 3,
  }) async {
    for (int i = 0; i < maxRetries; i++) {
      try {
        final response = await request();
        if (response.statusCode == 429 && i < maxRetries - 1) {
          await Future.delayed(Duration(seconds: 2 << i)); // Exponential backoff
          continue;
        }
        return response;
      } catch (e) {
        if (i == maxRetries - 1) rethrow;
      }
    }
    throw Exception('Max retries exceeded');
  }

  @override
  String get providerName => 'openai';
}
```

**LLM Use Cases**:
```dart
extension OpenAIUseCases on OpenAIProvider {
  Future<String> generateSummary(String transcript) async {
    return await generateCompletion(
      'Summarize this conversation in 2-3 sentences. Focus on key topics and outcomes.\n\nTranscript:\n$transcript',
      systemPrompt: 'You are a helpful assistant that creates concise summaries.',
    );
  }

  Future<List<ActionItem>> extractActionItems(String transcript) async {
    final response = await generateCompletion(
      'Extract action items from this conversation as JSON array.\nFormat: [{"description": "...", "assignee": "...", "deadline": "..."}]\n\nTranscript:\n$transcript',
      systemPrompt: 'You are a helpful assistant that extracts action items.',
    );
    return (jsonDecode(response) as List)
      .map((item) => ActionItem.fromJson(item))
      .toList();
  }
}
```

#### 3.4 OpenRouter Provider
**Status**: Pending

**Implementation**: Similar to OpenAI, but with OpenRouter-specific headers

```dart
class OpenRouterProvider implements ILlmProvider {
  final String apiKey;
  final String model;

  OpenRouterProvider({
    required this.apiKey,
    this.model = 'google/gemini-2.0-flash-001',
  });

  @override
  Future<String> generateCompletion(...) async {
    final response = await httpClient.post(
      Uri.parse('https://openrouter.ai/api/v1/chat/completions'),
      headers: {
        'Authorization': 'Bearer $apiKey',
        'HTTP-Referer': 'https://omi.app',
        'X-Title': 'Omi',
        'Content-Type': 'application/json',
      },
      body: jsonEncode({/* same as OpenAI */}),
    );
    // Parse response...
  }

  @override
  String get providerName => 'openrouter';
}
```

#### 3.5 Secure API Key Storage
**Status**: Pending

**Test File**:
- `app/test/services/llm/api_key_storage_test.dart`

**Implementation**:
```dart
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SecureApiKeyStorage {
  final FlutterSecureStorage storage;

  SecureApiKeyStorage([FlutterSecureStorage? storage])
    : storage = storage ?? const FlutterSecureStorage();

  Future<void> storeApiKey(String provider, String apiKey) async {
    await storage.write(key: 'llm_api_key_$provider', value: apiKey);
  }

  Future<String?> getApiKey(String provider) async {
    return await storage.read(key: 'llm_api_key_$provider');
  }

  Future<void> deleteApiKey(String provider) async {
    await storage.delete(key: 'llm_api_key_$provider');
  }
}
```

---

### Phase 4: Offline-First UX

#### 4.1 Network Status Service
**Status**: Pending
**Package**: `connectivity_plus` (already in pubspec.yaml)

**Files to Create**:
- `app/lib/services/network/network_status_service.dart`

**Test File**:
- `app/test/services/network/network_status_service_test.dart`

**Implementation**:
```dart
import 'package:connectivity_plus/connectivity_plus.dart';

class NetworkStatusService {
  final Connectivity connectivity;

  NetworkStatusService([Connectivity? connectivity])
    : connectivity = connectivity ?? Connectivity();

  Future<bool> isOnline() async {
    final result = await connectivity.checkConnectivity();
    return result.first != ConnectivityResult.none;
  }

  Stream<bool> get onConnectivityChanged {
    return connectivity.onConnectivityChanged
      .map((results) => results.first != ConnectivityResult.none);
  }
}
```

#### 4.2 Graceful LLM Degradation
**Status**: Pending

**Files to Modify**:
- `app/lib/providers/memories_provider.dart` - Add LLM status checks
- `app/lib/providers/message_provider.dart` - Add LLM status checks

**Pattern**:
```dart
class MemoriesProvider extends ChangeNotifier {
  final NetworkStatusService networkStatus;
  final SecureApiKeyStorage apiKeyStorage;

  Future<LlmResult> generateAiSummary(Conversation conversation) async {
    // Check API key
    final apiKey = await apiKeyStorage.getApiKey('openai');
    if (apiKey == null) {
      return LlmResult.error(
        'Configure LLM API key in settings to enable AI summaries',
        action: 'Go to Settings',
      );
    }

    // Check network
    final isOnline = await networkStatus.isOnline();
    if (!isOnline) {
      return LlmResult.error(
        'Network connection required for AI summaries',
        action: 'Try Again',
      );
    }

    // Generate summary
    try {
      final provider = OpenAIProvider(apiKey: apiKey);
      final summary = await provider.generateSummary(conversation.transcript);
      return LlmResult.success(summary);
    } catch (e) {
      return LlmResult.error('LLM request failed: $e');
    }
  }
}
```

#### 4.3 Offline Mode UI Indicators
**Status**: Pending

**Files to Modify**:
- `app/lib/core/app_shell.dart` - Add offline badge
- `app/lib/pages/home/home_page.dart` - Show LLM availability

**UI Elements**:
- Status bar badge: "Offline Mode" / "Online"
- LLM feature buttons: Show "Configure API" when unavailable
- Graceful error messages: "Network required" instead of crashes

---

## Testing Strategy

### Unit Tests (Following TDD)
**Pattern**: Write test → Make it fail (RED) → Implement (GREEN) → Refactor

**Test Files to Create**:
1. **Platform Tests**:
   - `app/test/utils/platform/codec_support_test.dart`

2. **Database Tests**:
   - `app/test/database/repositories/conversation_repository_test.dart`
   - `app/test/database/repositories/memory_repository_test.dart`
   - `app/test/database/repositories/message_repository_test.dart`
   - `app/test/database/repositories/settings_repository_test.dart`

3. **LLM Tests**:
   - `app/test/services/llm/openai_provider_test.dart`
   - `app/test/services/llm/openrouter_provider_test.dart`
   - `app/test/services/llm/api_key_storage_test.dart`

4. **Network Tests**:
   - `app/test/services/network/network_status_service_test.dart`

**Test Coverage Goal**: ≥ 80% for business logic

### Integration Tests
**Files to Create**:
- `app/integration_test/offline_mode_test.dart`
  - Test: App creates conversation offline
  - Test: LLM features show graceful errors when offline
  - Test: Data persists across app restarts

### Manual Testing
**Checklist**:
- [ ] Test on Android 13+ device (LC3 works)
- [ ] Test on Android 12 device (shows error)
- [ ] Test fully offline (airplane mode)
- [ ] Test LLM APIs with real keys
- [ ] Test network failure scenarios
- [ ] Test database with 1000+ conversations

---

## Success Criteria

- [ ] ✅ App works fully offline on Android 13+
- [ ] ✅ Clear error for Android < 13
- [ ] ✅ All conversations/memories stored in local SQLite
- [ ] ✅ OpenAI and OpenRouter APIs working
- [ ] ✅ API keys securely stored
- [ ] ✅ Graceful degradation when offline
- [ ] ✅ Zero backend API dependencies
- [ ] ✅ 80%+ test coverage
- [ ] ✅ Whisper transcription < 3x real-time
- [ ] ✅ SQLite queries < 100ms

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Android < 13 users locked out** | High | Show clear upgrade message, provide online mode fallback |
| **SQLite performance with large datasets** | Medium | Implement pagination, FTS5 indexes, query optimization |
| **LLM API costs** | Medium | User-controlled API keys, clear cost warnings, rate limiting |
| **Data migration from backend** | Medium | Out of scope for this spec, future migration tool |
| **Network flakiness** | Low | Retry logic with exponential backoff, queue failed requests |

---

## Next Steps (Priority Order)

1. **Start Phase 1**: Android version detection (quick win, validates approach)
2. **Phase 2 scaffolding**: Set up Drift, define schema (foundation)
3. **Phase 2 implementation**: Build repositories with TDD (core functionality)
4. **Phase 3**: Add LLM providers (value-add features)
5. **Phase 4**: Polish UX with offline indicators (user experience)
6. **Testing**: Comprehensive test suite following TEST.md

---

**Last Updated**: 2026-01-05
**Author**: AI Agent implementing Spec 002
