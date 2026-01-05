# PLAN.md - Implementation Roadmap

## TDD Workflow

For **EVERY** feature, follow this exact workflow:

1. **RED**: Write failing test that exercises the contract
2. **GREEN**: Write minimal code to make test pass
3. **REFACTOR**: Clean up while keeping tests green
4. **REPEAT**: Move to next scenario

**DO NOT** write implementation code before writing the test.

---

## Phase 1: Fix LC3 Audio Transcoding Bug

**Goal**: Make on-device Whisper transcription work on Android < 13

### Tasks

#### Task 1.1: Detect Android Version for Codec Selection

**Test (RED)**:
```dart
// File: app/test/utils/audio/codec_support_test.dart
void main() {
  test('supportsNativeLc3 returns true on Android 13+', () async {
    // Mock AndroidDeviceInfo with SDK 33
    final mockDeviceInfo = MockDeviceInfoPlugin();
    when(mockDeviceInfo.androidInfo).thenAnswer((_) async =>
      AndroidDeviceInfo(version: AndroidBuildVersion(sdkInt: 33)));

    final result = await supportsNativeLc3(mockDeviceInfo);
    expect(result, isTrue);
  });

  test('supportsNativeLc3 returns false on Android 12', () async {
    // Mock AndroidDeviceInfo with SDK 32
    final mockDeviceInfo = MockDeviceInfoPlugin();
    when(mockDeviceInfo.androidInfo).thenAnswer((_) async =>
      AndroidDeviceInfo(version: AndroidBuildVersion(sdkInt: 32)));

    final result = await supportsNativeLc3(mockDeviceInfo);
    expect(result, isFalse);
  });

  test('supportsNativeLc3 returns false on iOS', () async {
    final mockDeviceInfo = MockDeviceInfoPlugin();
    final result = await supportsNativeLc3(mockDeviceInfo);
    expect(result, isFalse);
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/utils/audio/codec_support.dart
import 'dart:io';
import 'package:device_info_plus/device_info_plus.dart';

Future<bool> supportsNativeLc3([DeviceInfoPlugin? deviceInfo]) async {
  if (!Platform.isAndroid) return false;

  final plugin = deviceInfo ?? DeviceInfoPlugin();
  final androidInfo = await plugin.androidInfo;
  return androidInfo.version.sdkInt >= 33; // Android 13+
}
```

**Refactor**: Add caching to avoid multiple device info queries

---

#### Task 1.2: Add Opus Fallback Transcoder

**Test (RED)**:
```dart
// File: app/test/utils/audio/audio_transcoder_test.dart
void main() {
  group('AudioTranscoderFactory with LC3 fallback', () {
    test('creates Lc3ToWavTranscoder on Android 13+', () async {
      // Mock Android 13
      when(mockCodecSupport.supportsNativeLc3()).thenAnswer((_) async => true);

      final transcoder = await AudioTranscoderFactory.createToWav(
        sourceCodec: BleAudioCodec.lc3FS1030,
        sampleRate: 16000,
      );

      expect(transcoder, isA<Lc3ToWavTranscoder>());
    });

    test('creates OpusToWavTranscoder on Android 12 when LC3 requested', () async {
      // Mock Android 12
      when(mockCodecSupport.supportsNativeLc3()).thenAnswer((_) async => false);

      final transcoder = await AudioTranscoderFactory.createToWav(
        sourceCodec: BleAudioCodec.lc3FS1030,
        sampleRate: 16000,
      );

      expect(transcoder, isA<OpusToWavTranscoder>());
    });

    test('fallback transcoder decodes Opus frames correctly', () async {
      final transcoder = OpusToWavTranscoder(sampleRate: 16000);

      // Load test Opus frame (from fixtures)
      final opusFrame = await loadOpusTestFrame();
      final wavBytes = transcoder.transcode(opusFrame);

      // Verify WAV header
      expect(wavBytes.sublist(0, 4), equals([0x52, 0x49, 0x46, 0x46])); // 'RIFF'
      expect(wavBytes.length, greaterThan(44)); // Has WAV header + data
    });
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/utils/audio/audio_transcoder.dart
class AudioTranscoderFactory {
  static Future<IAudioTranscoder> createToWav({
    required BleAudioCodec sourceCodec,
    required int sampleRate,
    int channels = 1,
  }) async {
    // Special handling for LC3: fallback to Opus on Android < 13
    if (sourceCodec == BleAudioCodec.lc3FS1030) {
      final supportsLc3 = await supportsNativeLc3();
      if (!supportsLc3) {
        debugPrint('[AudioTranscoderFactory] LC3 not supported, using Opus fallback');
        return OpusToWavTranscoder(sampleRate: sampleRate, channels: channels);
      }
    }

    // Existing switch statement
    switch (sourceCodec) {
      case BleAudioCodec.pcm8:
        return PcmToWavTranscoder(sampleRate: 8000, channels: channels);
      case BleAudioCodec.pcm16:
        return PcmToWavTranscoder(sampleRate: sampleRate, channels: channels);
      case BleAudioCodec.opus:
      case BleAudioCodec.opusFS320:
        return OpusToWavTranscoder(sampleRate: sampleRate, channels: channels);
      case BleAudioCodec.lc3FS1030:
        return Lc3ToWavTranscoder(sampleRate: sampleRate, channels: channels);
      default:
        return PcmToWavTranscoder(sampleRate: sampleRate, channels: channels);
    }
  }
}
```

---

#### Task 1.3: Update BLE Connection to Negotiate Codec

**Test (RED)**:
```dart
// File: app/test/services/devices/friend_pendant_connection_test.dart
void main() {
  test('negotiates Opus codec on Android 12 for Friend pendant', () async {
    // Mock Android 12
    when(mockCodecSupport.supportsNativeLc3()).thenAnswer((_) async => false);

    final connection = FriendPendantConnection(deviceInfo: mockDeviceInfo);
    await connection.connect(mockBtDevice);

    // Verify Opus codec was negotiated, not LC3
    verify(mockBtDevice.setAudioCodec(BleAudioCodec.opus)).called(1);
  });

  test('negotiates LC3 codec on Android 13 for Friend pendant', () async {
    // Mock Android 13
    when(mockCodecSupport.supportsNativeLc3()).thenAnswer((_) async => true);

    final connection = FriendPendantConnection(deviceInfo: mockDeviceInfo);
    await connection.connect(mockBtDevice);

    // Verify LC3 codec was negotiated
    verify(mockBtDevice.setAudioCodec(BleAudioCodec.lc3FS1030)).called(1);
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/services/devices/friend_pendant_connection.dart
class FriendPendantConnection {
  Future<void> connect(BtDevice device) async {
    // Determine best codec based on Android version
    final codec = await _selectOptimalCodec();

    // Negotiate codec with device
    await device.setAudioCodec(codec);

    // ... rest of connection logic
  }

  Future<BleAudioCodec> _selectOptimalCodec() async {
    final supportsLc3 = await supportsNativeLc3();
    if (supportsLc3) {
      return BleAudioCodec.lc3FS1030; // Best compression
    } else {
      return BleAudioCodec.opus; // Fallback for Android < 13
    }
  }
}
```

---

#### Task 1.4: Integration Test - End-to-End Transcription

**Test (RED)**:
```dart
// File: app/test/integration/offline_transcription_test.dart
void main() {
  testWidgets('transcribes audio from Friend pendant on Android 12', (tester) async {
    // Mock Android 12 environment
    when(mockCodecSupport.supportsNativeLc3()).thenAnswer((_) async => false);

    // Load test audio (Opus-encoded BLE frames)
    final opusFrames = await loadOpusTestFrames();

    // Simulate BLE connection and streaming
    final connection = FriendPendantConnection();
    await connection.connect(mockDevice);

    // Stream frames
    for (final frame in opusFrames) {
      connection.onAudioFrame(frame);
    }

    // Wait for transcription
    await tester.pumpAndSettle();

    // Verify transcription appeared
    final transcriptProvider = tester.read<TranscriptProvider>();
    expect(transcriptProvider.segments, isNotEmpty);
    expect(transcriptProvider.segments.first.text, contains('test audio'));
  });
}
```

**Implementation**: Ensure all components wired together correctly (no new code, just integration)

---

## Phase 2: Implement Local SQLite Database

**Goal**: Replace all backend API calls with local SQLite storage

### Tasks

#### Task 2.1: Define Drift Database Schema

**Test (RED)**:
```dart
// File: app/test/database/local_database_test.dart
void main() {
  late LocalDatabase db;

  setUp(() async {
    db = LocalDatabase.inMemory(); // Test database
  });

  tearDown(() async {
    await db.close();
  });

  test('creates conversation with all required fields', () async {
    final conversation = await db.createConversation(
      source: 'friend',
      language: 'en',
    );

    expect(conversation.id, isNotNull);
    expect(conversation.createdAt, isNotNull);
    expect(conversation.source, equals('friend'));
    expect(conversation.status, equals('in_progress'));
  });

  test('updates conversation transcript segments', () async {
    final conversation = await db.createConversation(source: 'friend');

    final segments = [
      SttSegment(text: 'Hello', start: 0.0, end: 1.0, speakerId: 0),
      SttSegment(text: 'World', start: 1.0, end: 2.0, speakerId: 0),
    ];

    await db.updateConversation(conversation.id, {
      'transcript_segments': jsonEncode(segments.map((s) => s.toJson()).toList()),
    });

    final updated = await db.getConversation(conversation.id);
    expect(updated.transcriptSegments, hasLength(2));
  });

  test('deletes conversation cascades to memories', () async {
    final conversation = await db.createConversation(source: 'friend');
    final memory = await db.createMemory(conversation.id);

    await db.deleteConversation(conversation.id);

    final deletedMemory = await db.getMemory(memory.id);
    expect(deletedMemory, isNull);
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/database/local_database.dart
import 'package:drift/drift.dart';
import 'package:drift/native.dart';

part 'local_database.g.dart';

class Conversations extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  IntColumn get startedAt => integer().nullable()();
  IntColumn get finishedAt => integer().nullable()();
  TextColumn get source => text()();
  TextColumn get language => text().withDefault(const Constant('en'))();
  TextColumn get structuredData => text().nullable()();
  TextColumn get transcriptSegments => text().nullable()();
  TextColumn get geolocation => text().nullable()();
  TextColumn get photos => text().nullable()();
  TextColumn get recordingFilePath => text().nullable()();
  TextColumn get status => text().withDefault(const Constant('in_progress'))();

  @override
  Set<Column> get primaryKey => {id};
}

class Memories extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  IntColumn get startedAt => integer().nullable()();
  IntColumn get finishedAt => integer().nullable()();
  TextColumn get conversationId => text().nullable().references(Conversations, #id, onDelete: KeyAction.cascade)();
  TextColumn get transcript => text()();
  TextColumn get summary => text().nullable()();
  TextColumn get emoji => text().nullable()();
  TextColumn get category => text().nullable()();
  TextColumn get actionItems => text().nullable()();
  TextColumn get events => text().nullable()();
  TextColumn get tags => text().nullable()();
  TextColumn get geolocation => text().nullable()();
  TextColumn get photos => text().nullable()();
  BoolColumn get discarded => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

class Messages extends Table {
  TextColumn get id => text()();
  IntColumn get createdAt => integer()();
  TextColumn get conversationId => text().nullable().references(Conversations, #id, onDelete: KeyAction.cascade)();
  TextColumn get text => text()();
  TextColumn get sender => text()(); // 'user' or 'assistant'
  TextColumn get type => text().withDefault(const Constant('text'))();

  @override
  Set<Column> get primaryKey => {id};
}

class Settings extends Table {
  TextColumn get key => text()();
  TextColumn get value => text()();
  IntColumn get updatedAt => integer()();

  @override
  Set<Column> get primaryKey => {key};
}

@DriftDatabase(tables: [Conversations, Memories, Messages, Settings])
class LocalDatabase extends _$LocalDatabase {
  LocalDatabase() : super(_openConnection());
  LocalDatabase.inMemory() : super(NativeDatabase.memory());

  @override
  int get schemaVersion => 1;

  // CRUD operations...
}

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dbFolder = await getApplicationDocumentsDirectory();
    final file = File(path.join(dbFolder.path, 'omi_offline.db'));
    return NativeDatabase(file);
  });
}
```

---

#### Task 2.2: Migrate Backend API Calls to Local Database

**Before**:
```dart
// File: app/lib/backend/http/api/conversations.dart
Future<List<Conversation>> getConversations({int limit = 50, int offset = 0}) async {
  final response = await makeApiCall(
    url: '${Env.apiBaseUrl}v1/conversations?limit=$limit&offset=$offset',
    headers: {},
    method: 'GET',
  );
  // ...
}
```

**After**:
```dart
// File: app/lib/services/conversation_service.dart
class ConversationService {
  final LocalDatabase db;

  Future<List<Conversation>> getConversations({int limit = 50, int offset = 0}) async {
    return await db.listConversations(limit: limit, offset: offset);
  }

  Future<Conversation> createConversation({required String source}) async {
    return await db.createConversation(source: source);
  }

  // ... all other conversation operations
}
```

**Test Strategy**:
- For each backend API endpoint, write test that exercises local database instead
- Mock `LocalDatabase` in tests to verify correct SQL queries
- Integration tests to ensure UI → Service → Database flow works

---

## Phase 3: Integrate External LLM APIs

**Goal**: Call OpenAI/OpenRouter APIs directly from Flutter app

### Tasks

#### Task 3.1: Implement OpenAI Provider

**Test (RED)**:
```dart
// File: app/test/services/llm/openai_provider_test.dart
void main() {
  test('generates summary from conversation transcript', () async {
    final mockClient = MockClient((request) async {
      expect(request.url.toString(), contains('openai.com'));
      expect(request.headers['Authorization'], contains('Bearer sk-'));

      return Response(jsonEncode({
        'choices': [
          {'message': {'content': 'This conversation was about testing.'}}
        ]
      }), 200);
    });

    final provider = OpenAIProvider(
      apiKey: 'sk-test123',
      model: 'gpt-4o-mini',
      httpClient: mockClient,
    );

    final summary = await provider.generateSummary(
      transcript: 'User: Test. Assistant: Testing.',
    );

    expect(summary, contains('testing'));
  });

  test('handles API rate limit with retry', () async {
    int callCount = 0;
    final mockClient = MockClient((request) async {
      callCount++;
      if (callCount < 3) {
        return Response('Rate limit exceeded', 429);
      }
      return Response(jsonEncode({
        'choices': [{'message': {'content': 'Success'}}]
      }), 200);
    });

    final provider = OpenAIProvider(
      apiKey: 'sk-test123',
      model: 'gpt-4o-mini',
      httpClient: mockClient,
    );

    final summary = await provider.generateSummary(transcript: 'Test');

    expect(callCount, equals(3)); // Retried 2 times
    expect(summary, equals('Success'));
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/services/llm/openai_provider.dart
class OpenAIProvider implements ILlmProvider {
  final String apiKey;
  final String model;
  final http.Client httpClient;

  OpenAIProvider({
    required this.apiKey,
    required this.model,
    http.Client? httpClient,
  }) : httpClient = httpClient ?? http.Client();

  @override
  Future<String> generateCompletion(
    String prompt, {
    String? systemPrompt,
    int maxTokens = 1000,
    double temperature = 0.7,
  }) async {
    final messages = [
      if (systemPrompt != null) {'role': 'system', 'content': systemPrompt},
      {'role': 'user', 'content': prompt},
    ];

    final response = await _callWithRetry(() async {
      return await httpClient.post(
        Uri.parse('https://api.openai.com/v1/chat/completions'),
        headers: {
          'Authorization': 'Bearer $apiKey',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'model': model,
          'messages': messages,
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

  Future<String> generateSummary({required String transcript}) async {
    return await generateCompletion(
      'Summarize this conversation in 2-3 sentences. Focus on key topics and outcomes.\n\nTranscript:\n$transcript',
      systemPrompt: 'You are a helpful assistant that creates concise summaries.',
    );
  }

  // ... other LLM use cases (action items, memory extraction, etc.)
}
```

---

#### Task 3.2: Secure API Key Storage

**Test (RED)**:
```dart
// File: app/test/services/llm/api_key_storage_test.dart
void main() {
  test('stores and retrieves OpenAI API key securely', () async {
    final storage = SecureApiKeyStorage(mockSecureStorage);

    await storage.storeApiKey('openai', 'sk-test123');
    final retrieved = await storage.getApiKey('openai');

    expect(retrieved, equals('sk-test123'));
    verify(mockSecureStorage.write(key: 'llm_api_key_openai', value: 'sk-test123')).called(1);
  });

  test('deletes API key', () async {
    final storage = SecureApiKeyStorage(mockSecureStorage);

    await storage.deleteApiKey('openai');

    verify(mockSecureStorage.delete(key: 'llm_api_key_openai')).called(1);
  });
}
```

**Implementation (GREEN)**: (Already shown in DESIGN.md)

---

## Phase 4: Offline-First UX

**Goal**: Handle offline scenarios gracefully

### Tasks

#### Task 4.1: Network Status Detection

**Test (RED)**:
```dart
// File: app/test/services/network_status_test.dart
void main() {
  test('detects when network is unavailable', () async {
    final mockConnectivity = MockConnectivity();
    when(mockConnectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.none);

    final networkStatus = NetworkStatusService(mockConnectivity);
    final isOnline = await networkStatus.isOnline();

    expect(isOnline, isFalse);
  });

  test('detects when network is available', () async {
    final mockConnectivity = MockConnectivity();
    when(mockConnectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.wifi);

    final networkStatus = NetworkStatusService(mockConnectivity);
    final isOnline = await networkStatus.isOnline();

    expect(isOnline, isTrue);
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/services/network_status_service.dart
class NetworkStatusService {
  final Connectivity connectivity;

  NetworkStatusService([Connectivity? connectivity])
    : connectivity = connectivity ?? Connectivity();

  Future<bool> isOnline() async {
    final result = await connectivity.checkConnectivity();
    return result != ConnectivityResult.none;
  }

  Stream<bool> onConnectivityChanged() {
    return connectivity.onConnectivityChanged.map((result) => result != ConnectivityResult.none);
  }
}
```

---

#### Task 4.2: Graceful LLM Feature Degradation

**Test (RED)**:
```dart
// File: app/test/providers/memory_provider_test.dart
void main() {
  test('shows "Configure API" prompt when API key missing', () async {
    final mockApiKeyStorage = MockApiKeyStorage();
    when(mockApiKeyStorage.getApiKey('openai')).thenAnswer((_) async => null);

    final memoryProvider = MemoryProvider(apiKeyStorage: mockApiKeyStorage);
    final result = await memoryProvider.generateAiSummary(conversation);

    expect(result.status, equals('api_key_required'));
    expect(result.message, contains('Configure LLM API'));
  });

  test('shows "Network required" message when offline', () async {
    final mockNetworkStatus = MockNetworkStatusService();
    when(mockNetworkStatus.isOnline()).thenAnswer((_) async => false);

    final memoryProvider = MemoryProvider(networkStatus: mockNetworkStatus);
    final result = await memoryProvider.generateAiSummary(conversation);

    expect(result.status, equals('offline'));
    expect(result.message, contains('Network connection required'));
  });
}
```

**Implementation (GREEN)**:
```dart
// File: app/lib/providers/memory_provider.dart
class MemoryProvider {
  Future<LlmResult> generateAiSummary(Conversation conversation) async {
    // Check API key
    final apiKey = await apiKeyStorage.getApiKey('openai');
    if (apiKey == null) {
      return LlmResult(
        status: 'api_key_required',
        message: 'Configure LLM API key in settings to enable AI summaries',
      );
    }

    // Check network
    final isOnline = await networkStatus.isOnline();
    if (!isOnline) {
      return LlmResult(
        status: 'offline',
        message: 'Network connection required for AI summaries',
      );
    }

    // Generate summary
    final provider = OpenAIProvider(apiKey: apiKey, model: 'gpt-4o-mini');
    final summary = await provider.generateSummary(transcript: conversation.transcript);

    return LlmResult(status: 'success', data: summary);
  }
}
```

---


## Testing Strategy

### Unit Tests
- Every public method has a test
- All contract interfaces mocked
- 80%+ code coverage for business logic

### Integration Tests
- End-to-end flows (BLE → Transcription → Database)
- LLM integration (prompt → API → response parsing)
- Database migrations (schema v1 → v2)

### Manual Testing
- Test on physical Android 12 device (LC3 fallback)
- Test on physical Android 13+ device (native LC3)
- Test with real Friend pendant (BLE audio streaming)
- Test with various LLM providers (OpenAI, OpenRouter)
- Test network failure scenarios (airplane mode, poor connection)

### Performance Testing
- Benchmark Whisper transcription speed (tiny/base/small models)
- Benchmark SQLite query performance (10k, 100k, 1M records)
- Benchmark LLM API latency (OpenAI, OpenRouter)
- Measure battery drain (on-device Whisper vs cloud STT)

---

## Rollout Plan

### Phase 1 (Week 1-2)
- LC3 bug fix + codec fallback
- Local SQLite database (basic CRUD)
- On-device Whisper integration
- Replace backend API calls with local DB

### Phase 2 (Week 3-4)
- External LLM API integration (OpenAI + OpenRouter)
- Offline-first UX (network status, graceful degradation)
- Full-text search (SQLite FTS5)

### Phase 3 (Week 5-6)
- Performance optimizations
- Comprehensive testing on multiple devices (Android 12, 13, 14)
- Battery impact testing
- Security review (API key storage)

### Post-Launch
- User feedback collection
- Bug fixes and refinements
- Documentation and guides
- Future spec: Data migration utility for existing backend users
