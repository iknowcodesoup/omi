# TEST.md - Test Scenarios & Requirements

## Testing Philosophy

**All tests MUST be**:
1. **Deterministic**: Same input → Same output (no flaky tests)
2. **Isolated**: Tests don't depend on each other
3. **Fast**: Unit tests < 100ms, integration tests < 5s
4. **Readable**: Test names describe the scenario clearly

**Coverage Requirements**:
- Business logic: ≥ 80%
- Contract interfaces: 100%
- Error handling: 100%

---

## Test Scenarios by Component

### 1. Audio Transcoding Tests

#### Unit Tests

**Test: Opus to WAV transcoding preserves audio quality**
```dart
test('OpusToWavTranscoder produces valid WAV with correct sample rate', () {
  final transcoder = OpusToWavTranscoder(sampleRate: 16000, channels: 1);

  // Load 1-second Opus test file (from fixtures/test_audio_opus_1s.opus)
  final opusBytes = loadFixture('test_audio_opus_1s.opus');

  final wavBytes = transcoder.transcode(opusBytes);

  // Verify WAV header
  expect(wavBytes[0], equals(0x52)); // 'R'
  expect(wavBytes[1], equals(0x49)); // 'I'
  expect(wavBytes[2], equals(0x46)); // 'F'
  expect(wavBytes[3], equals(0x46)); // 'F'

  // Verify sample rate in WAV header (bytes 24-27)
  final sampleRate = ByteData.view(wavBytes.buffer).getUint32(24, Endian.little);
  expect(sampleRate, equals(16000));

  // Verify audio data exists (more than just header)
  expect(wavBytes.length, greaterThan(44 + 16000 * 2)); // Header + ~1s of audio
});
```

**Test: LC3 fallback to Opus on Android 12**
```dart
test('AudioTranscoderFactory creates Opus transcoder when LC3 unsupported', () async {
  // Mock Android 12 (SDK 32)
  final mockDeviceInfo = MockDeviceInfoPlugin();
  when(mockDeviceInfo.androidInfo).thenAnswer((_) async =>
    AndroidDeviceInfo(version: AndroidBuildVersion(sdkInt: 32)));

  final transcoder = await AudioTranscoderFactory.createToWav(
    sourceCodec: BleAudioCodec.lc3FS1030,
    sampleRate: 16000,
    deviceInfo: mockDeviceInfo,
  );

  expect(transcoder, isA<OpusToWavTranscoder>());
  expect(transcoder.outputFormat, equals('wav'));
});
```

**Test: Corrupted Opus frame handling**
```dart
test('OpusToWavTranscoder skips corrupted frame and continues', () {
  final transcoder = OpusToWavTranscoder(sampleRate: 16000);

  final validFrame1 = loadFixture('opus_frame_valid_1.bin');
  final corruptedFrame = Uint8List.fromList([0xFF, 0xFF, 0xFF]); // Invalid Opus
  final validFrame2 = loadFixture('opus_frame_valid_2.bin');

  final wavBytes = transcoder.transcodeFrames([validFrame1, corruptedFrame, validFrame2]);

  // Should contain data from 2 valid frames (corrupted frame skipped)
  expect(wavBytes.length, greaterThan(44)); // Has WAV header + data
  // Verify audio duration is ~2 frames worth (not 3)
  final duration = (wavBytes.length - 44) / (16000 * 2); // bytes / (sample_rate * bytes_per_sample)
  expect(duration, closeTo(0.02, 0.01)); // ~20ms (2 frames at 10ms each)
});
```

#### Integration Tests

**Test: End-to-end BLE audio streaming to WAV**
```dart
testWidgets('BLE audio frames transcode to WAV for Whisper', (tester) async {
  // Mock BLE connection with Opus codec
  final mockDevice = MockBtDevice();
  when(mockDevice.audioCodec).thenReturn(BleAudioCodec.opus);

  // Simulate streaming 10 Opus frames (100ms of audio)
  final frames = List.generate(10, (i) => loadFixture('opus_frame_$i.bin'));

  final audioBuffer = AudioBuffer(
    transcoder: OpusToWavTranscoder(sampleRate: 16000),
  );

  for (final frame in frames) {
    audioBuffer.addFrame(frame);
  }

  final wavBytes = audioBuffer.getCompleteAudio();

  // Verify WAV is valid and has correct duration
  expect(wavBytes.sublist(0, 4), equals([0x52, 0x49, 0x46, 0x46])); // RIFF header
  final duration = (wavBytes.length - 44) / (16000 * 2);
  expect(duration, closeTo(0.1, 0.01)); // ~100ms
});
```

---

### 2. On-Device Whisper STT Tests

#### Unit Tests

**Test: Whisper transcribes English speech correctly**
```dart
test('OnDeviceWhisperProvider transcribes English audio', () async {
  final whisper = OnDeviceWhisperProvider(
    modelPath: 'test_assets/ggml-tiny.bin',
    language: 'en',
  );

  // Load 5-second English speech WAV file
  final wavBytes = loadFixture('english_speech_5s.wav');

  final result = await whisper.transcribe(wavBytes);

  expect(result, isNotNull);
  expect(result!.rawText, isNotEmpty);
  expect(result.segments, isNotEmpty);
  expect(result.segments.first.text, contains('hello')); // Known phrase in test audio
});
```

**Test: Whisper returns null for silence**
```dart
test('OnDeviceWhisperProvider returns null for silent audio', () async {
  final whisper = OnDeviceWhisperProvider(
    modelPath: 'test_assets/ggml-tiny.bin',
    language: 'en',
  );

  // Generate 5 seconds of silence (WAV format)
  final silence = generateSilentWav(durationSeconds: 5, sampleRate: 16000);

  final result = await whisper.transcribe(silence);

  expect(result, isNull); // No transcription for silence
});
```

**Test: Whisper handles multi-language audio**
```dart
test('OnDeviceWhisperProvider transcribes Spanish with language hint', () async {
  final whisper = OnDeviceWhisperProvider(
    modelPath: 'test_assets/ggml-tiny.bin',
    language: 'multi', // Auto-detect
  );

  final wavBytes = loadFixture('spanish_speech_5s.wav');

  final result = await whisper.transcribe(wavBytes, language: 'es');

  expect(result, isNotNull);
  expect(result!.rawText, contains('hola')); // Spanish greeting
});
```

**Test: Whisper transcription speed meets threshold**
```dart
test('OnDeviceWhisperProvider completes within 3x real-time', () async {
  final whisper = OnDeviceWhisperProvider(
    modelPath: 'test_assets/ggml-tiny.bin',
    language: 'en',
  );

  final wavBytes = loadFixture('english_speech_10s.wav'); // 10 seconds of audio
  final stopwatch = Stopwatch()..start();

  final result = await whisper.transcribe(wavBytes);

  stopwatch.stop();
  final processingTime = stopwatch.elapsedMilliseconds / 1000; // seconds

  expect(result, isNotNull);
  expect(processingTime, lessThan(30)); // 10s audio should process in < 30s (3x real-time)
});
```

#### Integration Tests

**Test: End-to-end transcription from BLE to text**
```dart
testWidgets('Friend pendant audio transcribed to text', (tester) async {
  await tester.pumpWidget(MyApp());

  // Mock BLE device connection
  final mockDevice = MockBtDevice();
  when(mockDevice.audioCodec).thenReturn(BleAudioCodec.opus);
  when(mockDevice.isConnected).thenReturn(true);

  // Simulate pairing
  final deviceProvider = tester.read<DeviceProvider>();
  await deviceProvider.connectToDevice(mockDevice);
  await tester.pumpAndSettle();

  // Stream Opus frames containing "Hello world" phrase
  final frames = loadFixture('hello_world_opus_frames.bin');
  for (final frame in frames) {
    deviceProvider.onAudioFrame(frame);
    await tester.pump(Duration(milliseconds: 10));
  }

  // Wait for transcription to complete
  await tester.pumpAndSettle(Duration(seconds: 5));

  // Verify transcript appears in UI
  expect(find.text('Hello world'), findsOneWidget);
});
```

---

### 3. Local SQLite Database Tests

#### Unit Tests

**Test: Conversation CRUD operations**
```dart
test('LocalDatabase creates and retrieves conversation', () async {
  final db = LocalDatabase.inMemory();

  final conversation = await db.createConversation(
    source: 'friend',
    language: 'en',
  );

  expect(conversation.id, isNotNull);
  expect(conversation.createdAt, isNotNull);
  expect(conversation.source, equals('friend'));

  final retrieved = await db.getConversation(conversation.id);
  expect(retrieved, isNotNull);
  expect(retrieved!.id, equals(conversation.id));
});

test('LocalDatabase updates conversation transcript', () async {
  final db = LocalDatabase.inMemory();
  final conversation = await db.createConversation(source: 'friend');

  final segments = [
    {'text': 'Hello', 'start': 0.0, 'end': 1.0, 'speakerId': 0},
    {'text': 'World', 'start': 1.0, 'end': 2.0, 'speakerId': 0},
  ];

  await db.updateConversation(conversation.id, {
    'transcriptSegments': jsonEncode(segments),
  });

  final updated = await db.getConversation(conversation.id);
  final parsedSegments = jsonDecode(updated!.transcriptSegments!);
  expect(parsedSegments, hasLength(2));
  expect(parsedSegments[0]['text'], equals('Hello'));
});

test('LocalDatabase deletes conversation and cascades to memories', () async {
  final db = LocalDatabase.inMemory();
  final conversation = await db.createConversation(source: 'friend');
  final memory = await db.createMemory(
    conversationId: conversation.id,
    transcript: 'Test memory',
  );

  await db.deleteConversation(conversation.id);

  final deletedConv = await db.getConversation(conversation.id);
  final deletedMem = await db.getMemory(memory.id);

  expect(deletedConv, isNull);
  expect(deletedMem, isNull); // Cascade delete
});
```

**Test: Memory search with full-text search**
```dart
test('LocalDatabase searches memories by keyword', () async {
  final db = LocalDatabase.inMemory();

  await db.createMemory(
    conversationId: 'conv1',
    transcript: 'Discussion about machine learning algorithms',
  );
  await db.createMemory(
    conversationId: 'conv2',
    transcript: 'Planning vacation to Hawaii',
  );
  await db.createMemory(
    conversationId: 'conv3',
    transcript: 'Learning new programming techniques',
  );

  final results = await db.searchMemories('learning');

  expect(results, hasLength(2)); // Matches "machine learning" and "Learning new"
  expect(results.any((m) => m.transcript.contains('machine learning')), isTrue);
  expect(results.any((m) => m.transcript.contains('Learning new')), isTrue);
});
```

**Test: Database performance with large datasets**
```dart
test('LocalDatabase queries 10k conversations in < 100ms', () async {
  final db = LocalDatabase.inMemory();

  // Insert 10,000 conversations
  for (int i = 0; i < 10000; i++) {
    await db.createConversation(source: 'friend');
  }

  final stopwatch = Stopwatch()..start();
  final conversations = await db.listConversations(limit: 50, offset: 0);
  stopwatch.stop();

  expect(conversations, hasLength(50));
  expect(stopwatch.elapsedMilliseconds, lessThan(100));
});
```

#### Integration Tests

**Test: Replace backend API with local database in app flow**
```dart
testWidgets('App creates conversation in local DB without backend', (tester) async {
  // Configure app to use local database (offline mode)
  final db = LocalDatabase.inMemory();
  await tester.pumpWidget(MyApp(database: db));

  // Start recording
  await tester.tap(find.byIcon(Icons.mic));
  await tester.pumpAndSettle();

  // Simulate transcription completion
  final conversationProvider = tester.read<ConversationProvider>();
  conversationProvider.addTranscriptSegment('Test transcript');
  await tester.pumpAndSettle();

  // Stop recording
  await tester.tap(find.byIcon(Icons.stop));
  await tester.pumpAndSettle();

  // Verify conversation saved to local DB (not backend API)
  final conversations = await db.listConversations(limit: 10);
  expect(conversations, hasLength(1));
  expect(conversations.first.transcriptSegments, contains('Test transcript'));
});
```

---

### 4. External LLM API Tests

#### Unit Tests

**Test: OpenAI provider generates summary**
```dart
test('OpenAIProvider calls API with correct payload', () async {
  final mockClient = MockClient((request) async {
    expect(request.url.toString(), equals('https://api.openai.com/v1/chat/completions'));
    expect(request.headers['Authorization'], equals('Bearer sk-test123'));

    final body = jsonDecode(request.body);
    expect(body['model'], equals('gpt-4o-mini'));
    expect(body['messages'], hasLength(2)); // System + user prompt
    expect(body['messages'][1]['content'], contains('Summarize this conversation'));

    return Response(jsonEncode({
      'choices': [{'message': {'content': 'Summary of the conversation.'}}]
    }), 200);
  });

  final provider = OpenAIProvider(
    apiKey: 'sk-test123',
    model: 'gpt-4o-mini',
    httpClient: mockClient,
  );

  final summary = await provider.generateSummary(
    transcript: 'User: Hello. Assistant: Hi there!',
  );

  expect(summary, equals('Summary of the conversation.'));
});
```

**Test: OpenAI provider handles rate limit**
```dart
test('OpenAIProvider retries on 429 rate limit', () async {
  int callCount = 0;
  final mockClient = MockClient((request) async {
    callCount++;
    if (callCount < 3) {
      return Response('Rate limit exceeded', 429, headers: {'Retry-After': '1'});
    }
    return Response(jsonEncode({
      'choices': [{'message': {'content': 'Success after retries.'}}]
    }), 200);
  });

  final provider = OpenAIProvider(
    apiKey: 'sk-test123',
    model: 'gpt-4o-mini',
    httpClient: mockClient,
  );

  final result = await provider.generateSummary(transcript: 'Test');

  expect(callCount, equals(3)); // Initial call + 2 retries
  expect(result, equals('Success after retries.'));
});
```

**Test: OpenRouter provider routing**
```dart
test('OpenRouterProvider routes to correct model', () async {
  final mockClient = MockClient((request) async {
    expect(request.url.toString(), equals('https://openrouter.ai/api/v1/chat/completions'));
    expect(request.headers['HTTP-Referer'], equals('https://omi.app'));

    final body = jsonDecode(request.body);
    expect(body['model'], equals('google/gemini-2.0-flash-001'));

    return Response(jsonEncode({
      'choices': [{'message': {'content': 'Gemini response.'}}]
    }), 200);
  });

  final provider = OpenRouterProvider(
    apiKey: 'or-test123',
    model: 'google/gemini-2.0-flash-001',
    httpClient: mockClient,
  );

  final result = await provider.generateCompletion('Test prompt');
  expect(result, equals('Gemini response.'));
});
```

**Test: API key storage security**
```dart
test('SecureApiKeyStorage encrypts API keys', () async {
  final mockSecureStorage = MockFlutterSecureStorage();

  final storage = SecureApiKeyStorage(mockSecureStorage);
  await storage.storeApiKey('openai', 'sk-secret123');

  verify(mockSecureStorage.write(
    key: 'llm_api_key_openai',
    value: 'sk-secret123',
  )).called(1);
});
```

#### Integration Tests

**Test: LLM-enhanced memory creation flow**
```dart
testWidgets('Create memory with AI summary', (tester) async {
  // Configure OpenAI provider with mock client
  final mockClient = MockClient((request) async {
    return Response(jsonEncode({
      'choices': [{'message': {'content': 'AI-generated summary of the meeting.'}}]
    }), 200);
  });

  await tester.pumpWidget(MyApp(
    llmProvider: OpenAIProvider(
      apiKey: 'sk-test123',
      model: 'gpt-4o-mini',
      httpClient: mockClient,
    ),
  ));

  // Create conversation
  final db = tester.read<LocalDatabase>();
  final conversation = await db.createConversation(source: 'friend');
  await db.updateConversation(conversation.id, {
    'transcriptSegments': jsonEncode([
      {'text': 'Meeting notes about project planning', 'start': 0.0, 'end': 5.0},
    ]),
  });

  // Navigate to conversation details
  await tester.tap(find.byType(ConversationCard).first);
  await tester.pumpAndSettle();

  // Tap "Create Memory with AI"
  await tester.tap(find.text('Create Memory with AI'));
  await tester.pumpAndSettle();

  // Verify memory created with AI summary
  final memories = await db.listMemories(limit: 10);
  expect(memories, hasLength(1));
  expect(memories.first.summary, equals('AI-generated summary of the meeting.'));
});
```

---

### 5. Offline-First UX Tests

#### Unit Tests

**Test: Network status detection**
```dart
test('NetworkStatusService detects offline state', () async {
  final mockConnectivity = MockConnectivity();
  when(mockConnectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.none);

  final service = NetworkStatusService(mockConnectivity);
  final isOnline = await service.isOnline();

  expect(isOnline, isFalse);
});

test('NetworkStatusService detects online state', () async {
  final mockConnectivity = MockConnectivity();
  when(mockConnectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.wifi);

  final service = NetworkStatusService(mockConnectivity);
  final isOnline = await service.isOnline();

  expect(isOnline, isTrue);
});
```

**Test: Graceful LLM feature degradation**
```dart
test('MemoryProvider shows API key prompt when unconfigured', () async {
  final mockApiKeyStorage = MockApiKeyStorage();
  when(mockApiKeyStorage.getApiKey('openai')).thenAnswer((_) async => null);

  final provider = MemoryProvider(apiKeyStorage: mockApiKeyStorage);
  final result = await provider.generateAiSummary(mockConversation);

  expect(result.status, equals('api_key_required'));
  expect(result.message, contains('Configure LLM API'));
  expect(result.actionButton, equals('Go to Settings'));
});

test('MemoryProvider shows offline message when network unavailable', () async {
  final mockNetworkStatus = MockNetworkStatusService();
  when(mockNetworkStatus.isOnline()).thenAnswer((_) async => false);

  final provider = MemoryProvider(
    networkStatus: mockNetworkStatus,
    apiKeyStorage: mockApiKeyStorage,
  );

  final result = await provider.generateAiSummary(mockConversation);

  expect(result.status, equals('offline'));
  expect(result.message, contains('Network connection required'));
});
```

#### Integration Tests

**Test: App works fully offline**
```dart
testWidgets('App functions without network connection', (tester) async {
  // Simulate offline environment
  final mockConnectivity = MockConnectivity();
  when(mockConnectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.none);

  await tester.pumpWidget(MyApp(
    connectivity: mockConnectivity,
    database: LocalDatabase.inMemory(),
  ));

  // Verify offline indicator
  expect(find.text('Offline Mode'), findsOneWidget);

  // Create conversation offline
  await tester.tap(find.byIcon(Icons.mic));
  await tester.pumpAndSettle();

  // Add transcript
  final conversationProvider = tester.read<ConversationProvider>();
  conversationProvider.addTranscriptSegment('Offline test');
  await tester.pumpAndSettle();

  // Stop recording
  await tester.tap(find.byIcon(Icons.stop));
  await tester.pumpAndSettle();

  // Verify conversation saved locally
  final db = tester.read<LocalDatabase>();
  final conversations = await db.listConversations();
  expect(conversations, hasLength(1));

  // Attempt AI summary (should show graceful error)
  await tester.tap(find.text('Generate Summary'));
  await tester.pumpAndSettle();

  expect(find.text('Network connection required'), findsOneWidget);
});
```

---

## Performance Benchmarks

### Whisper Transcription Speed

**Test: Tiny model processes 60s audio in < 180s (3x real-time)**
```dart
test('Whisper tiny model transcription speed benchmark', () async {
  final whisper = OnDeviceWhisperProvider(
    modelPath: 'assets/models/ggml-tiny.bin',
    language: 'en',
  );

  // Load 60-second audio file
  final wavBytes = loadFixture('english_speech_60s.wav');

  final stopwatch = Stopwatch()..start();
  final result = await whisper.transcribe(wavBytes);
  stopwatch.stop();

  expect(result, isNotNull);
  final processingTimeSeconds = stopwatch.elapsedMilliseconds / 1000;
  expect(processingTimeSeconds, lessThan(180)); // < 3x real-time

  print('Whisper tiny: 60s audio processed in ${processingTimeSeconds.toStringAsFixed(1)}s (${(processingTimeSeconds / 60).toStringAsFixed(2)}x real-time)');
});
```

### SQLite Query Performance

**Test: List 50 conversations from 100k records in < 100ms**
```dart
test('SQLite conversation query performance benchmark', () async {
  final db = LocalDatabase.inMemory();

  // Insert 100,000 conversations
  for (int i = 0; i < 100000; i++) {
    await db.createConversation(source: 'friend');
  }

  final stopwatch = Stopwatch()..start();
  final conversations = await db.listConversations(limit: 50, offset: 0);
  stopwatch.stop();

  expect(conversations, hasLength(50));
  expect(stopwatch.elapsedMilliseconds, lessThan(100));

  print('SQLite query: 50 conversations from 100k records in ${stopwatch.elapsedMilliseconds}ms');
});
```

**Test: Full-text search across 10k memories in < 200ms**
```dart
test('SQLite FTS5 search performance benchmark', () async {
  final db = LocalDatabase.inMemory();

  // Insert 10,000 memories with varied content
  for (int i = 0; i < 10000; i++) {
    await db.createMemory(
      conversationId: 'conv$i',
      transcript: 'Memory $i discussing various topics like ${['AI', 'travel', 'food', 'work'][i % 4]}',
    );
  }

  final stopwatch = Stopwatch()..start();
  final results = await db.searchMemories('AI');
  stopwatch.stop();

  expect(results, isNotEmpty);
  expect(stopwatch.elapsedMilliseconds, lessThan(200));

  print('SQLite FTS5: Searched 10k memories in ${stopwatch.elapsedMilliseconds}ms');
});
```

### LLM API Response Time

**Test: OpenAI API responds in < 10s for summary**
```dart
test('OpenAI API response time benchmark', () async {
  final provider = OpenAIProvider(
    apiKey: Env.openaiApiKey, // Real API key for benchmarking
    model: 'gpt-4o-mini',
  );

  final transcript = List.generate(100, (i) => 'Sentence $i about the meeting.').join(' ');

  final stopwatch = Stopwatch()..start();
  final summary = await provider.generateSummary(transcript: transcript);
  stopwatch.stop();

  expect(summary, isNotEmpty);
  expect(stopwatch.elapsedMilliseconds, lessThan(10000)); // < 10s

  print('OpenAI API: Summary generated in ${stopwatch.elapsedMilliseconds}ms');
});
```

---

## Manual Testing Checklist

### Device Testing

- [ ] Test on Android 12 device (LC3 fallback to Opus)
- [ ] Test on Android 13+ device (native LC3 support)
- [ ] Test on Android 14 device (latest Android)
- [ ] Test on iOS 15+ device (Opus codec)
- [ ] Test on low-end device (2GB RAM, Snapdragon 450)
- [ ] Test on mid-range device (4GB RAM, Snapdragon 720)
- [ ] Test on high-end device (8GB+ RAM, Snapdragon 8 Gen 2)

### Hardware Testing

- [ ] Test with real Friend pendant (BLE audio streaming)
- [ ] Test with OpenGlass device (if applicable)
- [ ] Test with phone microphone (fallback mode)
- [ ] Test BLE connection stability (10+ minute sessions)
- [ ] Test battery drain during 1-hour recording session

### Network Scenarios

- [ ] Test fully offline (airplane mode)
- [ ] Test poor network (throttled to 2G)
- [ ] Test intermittent network (WiFi/cellular switching)
- [ ] Test LLM API calls on metered connection
- [ ] Test graceful degradation when API quota exceeded

### Data Scenarios

- [ ] Test with empty database (first-time user)
- [ ] Test with 100 conversations
- [ ] Test with 1,000 conversations
- [ ] Test with 10,000 conversations (performance)
- [ ] Test migration from backend (50+ conversations)
- [ ] Test database corruption recovery

### Edge Cases

- [ ] Test app crash during conversation recording
- [ ] Test app backgrounded during transcription
- [ ] Test device reboot with pending transcriptions
- [ ] Test storage full scenario (> 95% disk usage)
- [ ] Test invalid API key handling
- [ ] Test API rate limit handling
- [ ] Test malformed audio data handling

---

## Continuous Integration Requirements

### Pre-Commit Checks
- All unit tests pass (< 30s total)
- Code coverage ≥ 80% for new code
- Linting passes (no errors, < 5 warnings)

### Pull Request Checks
- All unit tests pass
- All integration tests pass (< 5 min total)
- Performance benchmarks meet thresholds
- No new flaky tests introduced

### Release Checks
- All tests pass on physical Android 12, 13, 14 devices
- Manual testing checklist 100% complete
- Battery impact < 15% compared to baseline
- App size increase < 20MB
- Zero critical bugs in staging testing

---

## Test Fixtures

### Required Test Assets

```
test_assets/
├── audio/
│   ├── english_speech_5s.wav       # 5-second English speech sample
│   ├── english_speech_10s.wav      # 10-second English speech sample
│   ├── english_speech_60s.wav      # 60-second English speech sample
│   ├── spanish_speech_5s.wav       # 5-second Spanish speech sample
│   ├── silence_5s.wav              # 5 seconds of silence
│   ├── opus_frame_valid_1.bin      # Valid Opus frame
│   ├── opus_frame_valid_2.bin      # Valid Opus frame
│   ├── test_audio_opus_1s.opus     # 1-second Opus file
│   └── hello_world_opus_frames.bin # Opus frames containing "Hello world"
├── models/
│   └── ggml-tiny.bin               # Whisper tiny model for testing
└── data/
    ├── export_sample.json          # Sample backend export JSON
    └── migration_test_data.json    # Test data for migration scenarios
```

### Generating Test Fixtures

```bash
# Generate silence WAV file
ffmpeg -f lavfi -i anullsrc=r=16000:cl=mono -t 5 -acodec pcm_s16le test_assets/audio/silence_5s.wav

# Record test audio (requires microphone)
ffmpeg -f avfoundation -i ":0" -ar 16000 -ac 1 -t 5 test_assets/audio/english_speech_5s.wav

# Convert WAV to Opus
ffmpeg -i test_assets/audio/english_speech_5s.wav -c:a libopus -b:a 24k test_assets/audio/test_audio_opus_1s.opus
```
