# DESIGN.md - Full Offline Mode with LLM APIs

## Contract Definitions

### 1. Audio Transcoding Contract (BLE → Whisper)

**CODEC STRATEGY**: LC3-only (no fallbacks, no transcoding alternatives)

**Input**: BLE audio frames in LC3 format only
**Output**: WAV/PCM audio suitable for Whisper transcription
**Invariants**:
- Sample rate MUST be preserved (16kHz for Whisper tiny model)
- Audio duration MUST be preserved (no frame dropping)
- Output MUST be little-endian 16-bit PCM or WAV with valid header
- Transcoder MUST NOT fail silently (return empty bytes on error)

**Contract Interface**:
```dart
abstract class IAudioTranscoder {
  /// Transcode single audio chunk
  Uint8List transcode(Uint8List audioData);

  /// Transcode multiple frames (optimized batch processing)
  Uint8List transcodeFrames(List<Uint8List> frames);

  String get outputFormat; // 'wav' or 'pcm'
  String get mimeType;     // 'audio/wav' or 'audio/pcm'
}
```

**Codec Implementation**:

| Codec | Android Support | Transcoder Implementation | Fallback Strategy |
|-------|----------------|--------------------------|-------------------|
| **LC3** | Android 13+ only | `Lc3ToWavTranscoder` (native MediaCodec) | **NONE** - Android 13+ required |

**Platform Requirements**:
- **Minimum Android Version**: Android 13 (API level 33) for native LC3 MediaCodec support
- **No Opus Support**: Opus codec and all related transcoding code has been removed
- **No AAC Support**: AAC codec support has been removed
- **No PCM Variants**: Only LC3 codec is supported

**Rationale**:
- Simplifies codec handling by eliminating fallback logic
- Reduces app size by removing Opus/AAC decoder dependencies
- Leverages native Android MediaCodec performance for LC3
- Friend device hardware uses LC3 natively - no need for alternatives

**Error Handling**:
- **Scenario 1**: LC3 decode fails
  - **Response**: Log error with frame metadata, skip corrupted frame, continue processing
  - **Test**: Inject corrupted LC3 frame, verify transcoder skips it and processes next frame

- **Scenario 2**: Android version < 13 detected
  - **Response**: Show error: "Android 13+ required for offline mode. Please upgrade your device or use online mode."
  - **Test**: Mock Android 12 device, verify clear error message on connection attempt

- **Scenario 3**: MediaCodec not available
  - **Response**: Throw exception with diagnostic info, fail gracefully with user notification
  - **Test**: Mock MediaCodec unavailability, verify error handling

### 2. On-Device Whisper STT Contract (Audio → Text)

**Input**: WAV/PCM audio bytes (16kHz, mono, 16-bit)
**Output**: `SttTranscriptionResult` with segments, timestamps, speaker IDs
**Invariants**:
- Transcription MUST be non-empty for audible speech
- Segment timestamps MUST be monotonically increasing
- Audio duration MUST match sum of segment durations (±10% tolerance)
- Transcription MUST complete within 3x real-time (e.g., 10s audio → 30s max processing)

**Contract Interface**:
```dart
abstract class ISttProvider {
  Future<SttTranscriptionResult?> transcribe(
    Uint8List audioData, {
    double audioOffsetSeconds = 0,
    String? language,
  });

  void dispose();
}

class SttTranscriptionResult {
  final List<SttSegment> segments;
  final String rawText;
}

class SttSegment {
  final String text;
  final double start;
  final double end;
  final int speakerId;
}
```

**Whisper Model Selection**:
- **Tiny** (39 MB): 2-3x real-time, acceptable accuracy for most use cases
- **Base** (74 MB): 1.5-2x real-time, better accuracy for technical terms
- **Small** (244 MB): ~1x real-time, high accuracy but slower
- **Recommendation**: Default to Tiny, allow users to upgrade to Base/Small in settings

**Error Handling**:
- **Scenario 1**: Empty audio or silence detected
  - **Response**: Return null (no transcription), log debug message
  - **Test**: Send 5 seconds of silence, verify null return

- **Scenario 2**: Whisper model file missing
  - **Response**: Throw exception with clear message "Download Whisper model in settings"
  - **Test**: Delete model file, attempt transcription, verify error message

- **Scenario 3**: Audio format incompatible (not 16kHz mono)
  - **Response**: Attempt resampling if possible, otherwise throw format error
  - **Test**: Send 8kHz audio, verify resampling or clear error

### 3. Local SQLite Database Contract (App → Storage)

**Schema Design**:

```sql
-- Conversations table
CREATE TABLE conversations (
  id TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  started_at INTEGER,
  finished_at INTEGER,
  source TEXT, -- 'friend', 'openglass', 'phone_mic'
  language TEXT DEFAULT 'en',
  structured_data TEXT, -- JSON blob
  transcript_segments TEXT, -- JSON array of segments
  geolocation TEXT, -- JSON {lat, lng}
  photos TEXT, -- JSON array of photo paths
  recording_file_path TEXT,
  status TEXT DEFAULT 'in_progress' -- 'in_progress', 'completed', 'discarded'
);

-- Memories table (derived from conversations)
CREATE TABLE memories (
  id TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  started_at INTEGER,
  finished_at INTEGER,
  conversation_id TEXT,
  transcript TEXT,
  summary TEXT,
  emoji TEXT,
  category TEXT,
  action_items TEXT, -- JSON array
  events TEXT, -- JSON array
  tags TEXT, -- JSON array
  geolocation TEXT, -- JSON {lat, lng}
  photos TEXT, -- JSON array
  discarded BOOLEAN DEFAULT 0,
  FOREIGN KEY(conversation_id) REFERENCES conversations(id)
);

-- Messages table (chat feature)
CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  conversation_id TEXT,
  text TEXT NOT NULL,
  sender TEXT, -- 'user' or 'assistant'
  type TEXT DEFAULT 'text', -- 'text', 'daySummary', 'migratedMemory'
  FOREIGN KEY(conversation_id) REFERENCES conversations(id)
);

-- Settings table (key-value store)
CREATE TABLE settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at INTEGER NOT NULL
);

-- Full-text search indexes
CREATE VIRTUAL TABLE memories_fts USING fts5(
  id UNINDEXED,
  transcript,
  summary,
  content='memories',
  content_rowid='rowid'
);

CREATE VIRTUAL TABLE conversations_fts USING fts5(
  id UNINDEXED,
  transcript_segments,
  content='conversations',
  content_rowid='rowid'
);
```

**Invariants**:
- All timestamps MUST be stored as Unix epoch milliseconds (INTEGER)
- All IDs MUST be UUIDs (TEXT)
- JSON fields MUST be valid JSON or NULL
- Foreign keys MUST be enforced (ON DELETE CASCADE for conversations → memories)
- Full-text search indexes MUST be updated atomically with main tables

**Data Access Patterns**:
```dart
abstract class ILocalDatabase {
  // Conversations
  Future<Conversation> createConversation({required String source});
  Future<Conversation?> getConversation(String id);
  Future<List<Conversation>> listConversations({int limit = 50, int offset = 0});
  Future<void> updateConversation(String id, Map<String, dynamic> updates);
  Future<void> deleteConversation(String id);

  // Memories
  Future<Memory> createMemory(Conversation conversation);
  Future<Memory?> getMemory(String id);
  Future<List<Memory>> listMemories({int limit = 50, int offset = 0});
  Future<List<Memory>> searchMemories(String query);
  Future<void> updateMemory(String id, Map<String, dynamic> updates);
  Future<void> deleteMemory(String id);

  // Messages
  Future<Message> createMessage({
    required String conversationId,
    required String text,
    required String sender,
  });
  Future<List<Message>> listMessages(String conversationId);

  // Settings
  Future<String?> getSetting(String key);
  Future<void> setSetting(String key, String value);
}
```

### 4. External LLM API Contract (App → OpenAI/OpenRouter)

**Provider Abstraction**:
```dart
abstract class ILlmProvider {
  Future<String> generateCompletion(
    String prompt, {
    String? systemPrompt,
    int maxTokens = 1000,
    double temperature = 0.7,
  });

  String get providerName; // 'openai' or 'openrouter'
}

class OpenAIProvider implements ILlmProvider {
  final String apiKey;
  final String model; // 'gpt-4o-mini', 'gpt-4', 'o1-preview', etc.

  @override
  Future<String> generateCompletion(...) async {
    // Call OpenAI API
    final response = await http.post(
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
    // Parse response...
  }
}

class OpenRouterProvider implements ILlmProvider {
  final String apiKey;
  final String model; // 'google/gemini-2.0-flash-001', 'anthropic/claude-3.5-sonnet', etc.

  @override
  Future<String> generateCompletion(...) async {
    // Call OpenRouter API (proxies to multiple LLM providers)
    final response = await http.post(
      Uri.parse('https://openrouter.ai/api/v1/chat/completions'),
      headers: {
        'Authorization': 'Bearer $apiKey',
        'HTTP-Referer': 'https://omi.app',
        'X-Title': 'Omi',
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'model': model,
        'messages': [
          if (systemPrompt != null) {'role': 'system', 'content': systemPrompt},
          {'role': 'user', 'content': prompt},
        ],
      }),
    );
    // Parse response...
  }
}
```

**LLM Use Cases**:

1. **Conversation Summary**:
   - **Input**: Transcript segments from conversation
   - **Output**: 2-3 sentence summary
   - **Prompt Template**:
     ```
     Summarize this conversation in 2-3 sentences. Focus on key topics and outcomes.

     Transcript:
     {transcript}
     ```

2. **Action Items Extraction**:
   - **Input**: Transcript segments
   - **Output**: JSON array of action items
   - **Prompt Template**:
     ```
     Extract action items from this conversation as JSON array.
     Format: [{"description": "...", "assignee": "...", "deadline": "..."}]

     Transcript:
     {transcript}
     ```

3. **Memory Extraction**:
   - **Input**: Transcript segments
   - **Output**: Structured memory (title, summary, category, emoji)
   - **Prompt Template**:
     ```
     Extract a memorable moment from this conversation.
     Return JSON: {"title": "...", "summary": "...", "category": "...", "emoji": "..."}

     Transcript:
     {transcript}
     ```

4. **Trend Analysis**:
   - **Input**: Multiple memories over time period
   - **Output**: Insights about patterns/trends
   - **Prompt Template**:
     ```
     Analyze these memories for trends and patterns.
     Provide 3-5 key insights.

     Memories:
     {memories_json}
     ```

**Error Handling**:
- **Scenario 1**: No network connection
  - **Response**: Show "LLM features require network connection" message, cache request for later
  - **Test**: Disable network, attempt summary generation, verify graceful error

- **Scenario 2**: Invalid API key
  - **Response**: Show "Configure LLM API key in settings" prompt with link to settings
  - **Test**: Use invalid API key, verify clear error message and navigation to settings

- **Scenario 3**: API rate limit exceeded
  - **Response**: Exponential backoff retry (1s, 2s, 4s), then show "LLM API rate limit reached, try again later"
  - **Test**: Mock rate limit response, verify retry logic and user message

- **Scenario 4**: API timeout (>30s)
  - **Response**: Cancel request, show "LLM request timed out" message
  - **Test**: Mock slow API, verify 30s timeout and error message

**API Key Security**:
```dart
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SecureApiKeyStorage {
  final storage = const FlutterSecureStorage();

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

## Scenarios

### Scenario 1: First-Time User - Fully Offline

**Setup**:
- Fresh app install on Android 13+ device
- No network connection
- Friend pendant paired via BLE
- Whisper tiny model downloaded in app

**Flow**:
1. User opens app → no auth screen, goes directly to home
2. App validates Android version (13+) for LC3 codec support
3. User pairs Friend pendant → BLE connection established with LC3 codec
4. User starts recording → audio frames stream via BLE in LC3 format
5. Frames are transcoded: LC3 → WAV via `Lc3ToWavTranscoder` (native MediaCodec)
6. WAV audio sent to `OnDeviceWhisperProvider` → transcription appears in real-time
7. Conversation saved to local SQLite database
8. User taps "Create Memory" → memory saved locally
9. Summary/action items buttons show "Configure LLM API to enable" (graceful degradation)

**Invariants**:
- No backend API calls made ✅
- All data stored in SQLite ✅
- Transcription works offline ✅
- LLM features clearly disabled with explanation ✅
- Only LC3 codec used (no fallbacks) ✅

### Scenario 2: LLM-Enhanced Memory Creation

**Setup**:
- Offline mode enabled
- OpenAI API key configured
- Network available
- User just finished a conversation

**Flow**:
1. Conversation transcribed offline → saved to SQLite
2. User taps "Create Memory with AI Summary"
3. App reads conversation transcript from SQLite
4. App constructs prompt: "Summarize this conversation..."
5. App calls OpenAI API directly (no backend proxy)
6. OpenAI returns summary + action items + emoji
7. App saves memory to SQLite with LLM-generated fields
8. User sees enriched memory with summary/action items

**Invariants**:
- Conversation exists in SQLite before LLM call ✅
- LLM call is optional (user can skip) ✅
- Memory is created even if LLM call fails ✅
- API key securely stored in flutter_secure_storage ✅

---

## Non-Functional Requirements

### Performance
- **Conversation Query Latency**: < 100ms for 10,000 conversations
- **Memory Search Latency**: < 200ms for full-text search across 10,000 memories
- **Whisper Transcription Speed**: 2-3x real-time for Tiny model on mid-range devices
- **LLM API Response Time**: < 10s for summary generation (dependent on external API)
- **Database Write Throughput**: > 100 inserts/sec for bulk import operations

### Reliability
- **Offline Data Integrity**: No data loss if app crashes during write (use SQLite transactions)
- **LC3 Codec Reliability**: 100% decode success rate on Android 13+ devices with valid LC3 frames
- **LLM API Retry Success**: 95% success rate after 3 retries with exponential backoff
- **Database Migration Success**: Zero data corruption during schema migrations (use drift migrations)

### Security
- **API Key Storage**: All LLM API keys encrypted at rest using flutter_secure_storage
- **Local Database Encryption**: Optional SQLite encryption using SQLCipher (add in future)
- **Network Requests**: All LLM API calls use HTTPS with certificate pinning
- **User Consent**: Explicit opt-in required before any external LLM API calls (show cost warning)

### Usability
- **Offline Mode Indicator**: Clear status bar showing "Offline Mode" + LLM availability
- **Graceful Degradation**: All features work offline except LLM analysis (which shows clear "Configure API" prompts)
- **Error Messages**: User-friendly error messages for all failure scenarios (no technical jargon)
- **First-Run Experience**: App works immediately without backend setup or account creation

---

## Open Questions

1. **Q**: Should we implement local vector embeddings for semantic search without external APIs?
   **A**: Out of scope for this spec. Use SQLite FTS5 for full-text search only. Semantic search requires embeddings API (OpenAI) or on-device embedding model (too large for mobile).

2. **Q**: How to handle multi-device sync if user has multiple phones?
   **A**: Out of scope for this spec. Future spec could implement P2P sync (Syncthing) or optional cloud sync (user-owned backend).

3. **Q**: Should we support custom LLM providers beyond OpenAI/OpenRouter?
   **A**: Yes, design `ILlmProvider` interface to be extensible. Users can add custom providers via settings (future enhancement).

4. **Q**: What happens to users with existing backend data?
   **A**: They start fresh in offline mode. Data migration/import is deferred to a future spec. Users who need their historical data can continue using backend mode.
