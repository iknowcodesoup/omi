---
status: in-progress
created: '2026-01-05'
tags: []
priority: high
created_at: '2026-01-05T03:36:25.880Z'
updated_at: '2026-01-05T11:56:41.999Z'
depends_on:
  - 001-single-user-transformation
transitions:
  - status: in-progress
    at: '2026-01-05T11:56:41.999Z'
---

# full-offline-mode-with-llm-apis

> **Status**: ⏳ In progress · **Priority**: High · **Created**: 2026-01-05
> **SDD + TDD ENFORCED**: Read DESIGN.md → Write tests → Implement

---

## Overview

**Problem Statement:**

The Omi application currently requires a network connection to the backend API (https://api.omiapi.com/) for core functionality including conversations, memories, messages, and transcription. While significant offline infrastructure exists (SharedPreferences caching, pending memories queue, local audio storage via WAL system), the app cannot function without the backend. Additionally, the on-device Whisper transcription implementation (from spec 001) has a critical bug preventing it from processing audio on Android devices < 13 due to LC3 codec decoding failures.

Users want a fully offline-capable Omi app that works without any backend dependency while retaining the ability to use external LLM APIs (OpenAI, OpenRouter, etc.) directly from the Flutter app for summaries, action items, memory extraction, and trend analysis.

**Expected Impact:**

* **Complete Offline Operation**: App functions fully without backend server - conversations, memories, messages stored locally
* **Fixed Transcription**: On-device Whisper transcription works on all Android versions (no LC3 dependency issues)
* **Retained LLM Features**: External LLM APIs (OpenAI, OpenRouter) accessible directly from Flutter app for analysis
* **Simplified Architecture**: No backend server required for core functionality - reduces deployment complexity by ~40%
* **Local-First Data**: SQLite database for all user data - conversations, memories, messages, settings
* **Offline-First UX**: All features work without network, with graceful degradation for LLM-dependent features

**Bounded Context(s):**
- [ ] Firmware (Device) - No changes required
- [X] Mobile Client - Replace backend API calls with local SQLite, fix audio transcoding, integrate LLM APIs directly
- [ ] Backend Services - Out of scope (will be optional/deprecated for offline mode)
- [ ] AI/ML Pipeline - Partially in scope (on-device Whisper only, external LLMs called from Flutter)

---

## Sub-Specs (MUST READ IN ORDER)

**MANDATORY READING ORDER FOR AI AGENTS:**

1. **[DESIGN.md](DESIGN.md)** - Read this FIRST
   - Defines contracts, scenarios, and invariants
   - NO CODE until contracts are defined
   - Identifies forbidden cross-context connections

2. **[PLAN.md](PLAN.md)** - Read this SECOND
   - TDD workflow: Red → Green → Refactor
   - Scaffolding phases (structure before logic)
   - Contract testing requirements

3. **[TEST.md](TEST.md)** - Read this THIRD
   - Scenario-based test cases
   - Determinism requirements (no flaky tests)
   - Coverage expectations

---

## AI Development Flow (Omi-Specific)

### Step 1: Read Before Touching Code

**CRITICAL:** Do NOT write code until you've read:

```bash
# Read in this exact order:
1. DESIGN.md    # Understand contracts and scenarios
2. PLAN.md      # Understand TDD workflow
3. TEST.md      # Understand test requirements
4. This README  # Understand context boundaries
```

### Step 2: Respect Bounded Contexts

**FORBIDDEN CONNECTIONS (Offline Mode):**

```
❌ Firmware → Backend (MUST go through Mobile Client)
❌ Firmware → AI Pipeline (MUST be device-agnostic)
❌ Mobile Client → Backend Database (Backend is optional/deprecated)
❌ Audio Transcoders → Whisper STT (MUST output standardized WAV/PCM format)
❌ LLM Clients → Local Database (READ-ONLY for context, no writes)
```

**ALLOWED CONNECTIONS (Offline Mode):**

```
✅ Firmware → Mobile Client (via BLE contract - no changes)
✅ Mobile Client → Local SQLite (owns all user data)
✅ Mobile Client → Audio Transcoders (Opus/PCM/LC3 → WAV)
✅ Mobile Client → On-Device Whisper (WAV → Transcription)
✅ Mobile Client → External LLM APIs (OpenAI/OpenRouter for analysis)
✅ Mobile Client → flutter_secure_storage (encrypted API key storage)
```

### Step 3: Create New Chat Session Per Context

**DO NOT mix contexts in a single chat session.**

Create separate chat sessions for:

- **Firmware Development**: Focus on device logic, BLE transmission, SD card storage
  - Technologies: C, Zephyr RTOS, nRF chips, Opus codec
  - Files: `omi/firmware/`
  - Tests: `omi/firmware/test/`

- **Mobile Client Development**: Focus on UI, BLE orchestration, WebSocket management
  - Technologies: Flutter, Dart, Provider, BLE, WebSocket
  - Files: `app/lib/`
  - Tests: `app/test/`

- **Backend Development**: Focus on API, conversation management, user auth
  - Technologies: Python, FastAPI, Firebase, Redis
  - Files: `backend/`
  - Tests: `backend/tests/`

- **AI Pipeline Development**: Focus on STT, LLM processing, embeddings
  - Technologies: Python, Deepgram, OpenAI, Pinecone
  - Files: `backend/utils/stt/`, `backend/utils/llm/`, `backend/utils/retrieval/`
  - Tests: `backend/tests/ai/`

### Step 4: Follow TDD Workflow (Non-Negotiable)

**For EVERY feature:**

1. **RED**: Write failing test
   ```bash
   # Example: Backend conversation creation
   pytest backend/tests/test_conversation.py::test_create_conversation
   # Output: FAILED (assertion error)
   ```

2. **GREEN**: Write minimal code to pass
   ```python
   # Minimal implementation (hardcoded is OK initially)
   def create_conversation(user_id: str):
       return {"id": "test-123", "user_id": user_id}
   ```

3. **REFACTOR**: Clean up while keeping tests green
   ```python
   # Proper implementation
   def create_conversation(user_id: str):
       conversation = Conversation(user_id=user_id)
       db.save(conversation)
       return conversation.to_dict()
   ```

4. **REPEAT**: Next scenario

### Step 5: Environment Setup Per Context

**Firmware:**
```bash
cd omi/firmware
# Install Zephyr SDK, nRF tools
west build -b nrf52840dk_nrf52840 omi
```

**Mobile Client:**
```bash
cd app
flutter pub get
flutter test  # Run tests
flutter run   # Launch app
```

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
pytest  # Run tests
uvicorn main:app --reload  # Start server
```

**AI Pipeline:**
```bash
cd backend
# Same venv as backend
pytest tests/ai/  # Run AI-specific tests
```

---

## Quick Summary

**What:**

Transform Omi into a fully offline-capable application by replacing all backend API dependencies with local SQLite storage, fixing the on-device Whisper transcription bug (LC3 codec issue on Android < 13), and integrating external LLM APIs (OpenAI, OpenRouter) directly in the Flutter app for analysis features. The app will store conversations, memories, and messages locally while still leveraging cloud LLMs for summaries, action items, and memory extraction when network is available.

**Why:**

The current architecture forces users to run a backend server even for personal use. Existing offline infrastructure (caching, WAL audio storage, pending queues) proves the app can work locally, but API dependencies prevent true offline operation. The on-device Whisper implementation from spec 001 has a critical bug where LC3 audio codec decoding fails on Android < 13, making transcription unusable on most devices. Users want a standalone app that works offline while retaining LLM-powered intelligence features.

**How:**

1. **Fix Audio Pipeline**: Replace LC3ToRawPcmTranscoder with codec-agnostic implementation supporting Opus/PCM for Android < 13, add fallback transcoder chain
2. **Local Database**: Implement SQLite schema for conversations, memories, messages, settings; migrate all backend API calls to local DB operations
3. **On-Device Transcription**: Ensure OnDeviceWhisperProvider receives properly decoded PCM/WAV audio from all BLE codecs
4. **External LLM Integration**: Add direct Flutter HTTP clients for OpenAI API and OpenRouter API; implement prompt templates for summaries, action items, memory extraction
5. **Offline-First UX**: Add network status detection; gracefully degrade LLM features when offline; show clear status indicators


---

## Critical Bug: LC3 Transcoding Failure on Android < 13

### Root Cause Analysis

The current implementation in [audio_transcoder.dart:287-388](../../app/lib/utils/audio/audio_transcoder.dart#L287-L388) uses Android's native MediaCodec API to decode LC3 audio frames:

```dart
class Lc3ToRawPcmTranscoder implements IAudioTranscoder {
  static const platform = MethodChannel('com.friend.ios/lc3decoder');
  // ... uses platform.invokeMethod('decode', ...) to call native Android LC3 decoder
}
```

**Problem**: Android's MediaCodec LC3 support was added in **Android 13 (API 33)**. Devices running Android 12 and below fail with:

```
E/Lc3Decoder: Failed to initialize LC3 decoder: Failed to initialize audio/lc3,
              error 0xfffffffe (NAME_NOT_FOUND)
I/flutter: [LC3ToRawPcm] Platform decode error: PlatformException(DECODE_ERROR,
           LC3 decoding requires Android 13+, null, null)
```

This causes OnDeviceWhisperProvider to receive empty audio data, resulting in:

```
I/flutter: Result = {@type: error, message: failed to process audio}
I/flutter: [OnDeviceWhisper] Transcription error: Exception: failed to process audio
```

### Solution: Fallback Transcoder Chain

**Option 1: Opus Fallback for Android < 13** (Recommended)
- Friend pendant firmware supports multiple codecs: Opus, PCM, LC3
- On Android < 13: Switch BLE connection to Opus codec instead of LC3
- Use existing `OpusToWavTranscoder` which works on all Android versions
- Advantages: Proven codec, good compression, wide compatibility
- Disadvantages: Requires BLE codec negotiation/switching logic

**Option 2: Pure Dart LC3 Decoder** (Backup)
- Implement LC3 decoding in pure Dart (no native dependencies)
- Advantages: Works on all Android versions, no codec switching needed
- Disadvantages: Slower performance (~5-10x slower than native), higher CPU/battery usage
- Reference: [liblc3 C implementation](https://github.com/google/liblc3) could be ported to Dart/FFI

**Recommended Approach**: Implement Option 1 first (codec switching to Opus on Android < 13), then add Option 2 as fallback if codec negotiation fails.

### Implementation Steps for Codec Fallback

1. **Detect Android Version**:
   ```dart
   import 'package:device_info_plus/device_info_plus.dart';

   Future<bool> supportsNativeLc3() async {
     if (!Platform.isAndroid) return false;
     final androidInfo = await DeviceInfoPlugin().androidInfo;
     return androidInfo.version.sdkInt >= 33; // Android 13+
   }
   ```

2. **BLE Codec Negotiation**:
   ```dart
   // In BLE connection setup:
   final codec = await supportsNativeLc3()
     ? BleAudioCodec.lc3FS1030
     : BleAudioCodec.opus; // Fallback to Opus on older devices
   ```

3. **Dynamic Transcoder Selection**:
   ```dart
   class AudioTranscoderFactory {
     static IAudioTranscoder createToWav({
       required BleAudioCodec sourceCodec,
       required int sampleRate,
     }) {
       if (sourceCodec == BleAudioCodec.lc3FS1030 && !await supportsNativeLc3()) {
         // Fallback: Use Opus transcoder if device doesn't support LC3
         return OpusToWavTranscoder(sampleRate: sampleRate);
       }
       // ... existing switch statement
     }
   }
   ```

4. **Graceful Error Handling**:
   ```dart
   // In Lc3ToRawPcmTranscoder:
   @override
   Uint8List transcodeFrames(List<Uint8List> frames) {
     try {
       return _decodeLc3Native(combined);
     } catch (e) {
       debugPrint('[LC3ToRawPcm] Fallback: LC3 decode failed, attempting passthrough');
       // Return raw frames for Whisper to attempt decoding directly
       return combined;
     }
   }
   ```

---

## Bounded Context Responsibilities

| Context | This Feature's Responsibilities | Out of Scope |
|---------|--------------------------------|--------------|
| **Firmware** | No changes - firmware remains BLE-only, codec-agnostic audio streaming | ❌ Firmware MUST NOT implement transcription, database logic, or LLM integration |
| **Mobile Client** | Implement SQLite database for all data; fix LC3 transcoder fallback for Android < 13; integrate on-device Whisper for all codecs; add direct HTTP clients for OpenAI/OpenRouter APIs; implement offline-first UX with network detection | ❌ Mobile MUST NOT require backend API for core functionality (conversations/memories/messages); MUST NOT implement custom LLM models on-device; MUST NOT bypass user consent for external LLM API calls |
| **Backend** | Optional/deprecated for offline mode - no changes required | ❌ Backend MUST NOT be required for app operation in offline mode |
| **AI Pipeline** | On-device Whisper transcription only; External LLM APIs called directly from Flutter app | ❌ AI Pipeline MUST NOT require backend server; MUST NOT implement on-device LLM inference (too resource-intensive) |

---

## Contract Checklist (Before Implementation)

- [ ] BLE protocol contract defined (Firmware ↔ Mobile) - No changes, already defined
- [ ] SQLite schema contract defined (Mobile ↔ Local DB) - Conversations, Memories, Messages, Settings tables
- [ ] Audio transcoding contract defined (Mobile ↔ Transcoders) - Opus/PCM/LC3 → WAV/PCM for Whisper
- [ ] Whisper STT contract defined (Mobile ↔ OnDeviceWhisper) - Audio bytes → Transcription segments
- [ ] External LLM API contract defined (Mobile ↔ OpenAI/OpenRouter) - Prompts → Summaries/ActionItems/MemoryExtraction
- [ ] Error handling contract defined (all contexts) - Offline mode, network failures, transcoding failures, LLM API failures
- [ ] All contracts have tests on BOTH sides (where applicable)

---

## Implementation Checklist (During Development)

### Phase 1: Scaffolding
- [ ] Folder structure created (no logic)
- [ ] Interfaces defined (no implementations)
- [ ] Test scaffolding exists
- [ ] Compiles/builds successfully

### Phase 2: Tests First
- [ ] All scenarios from DESIGN.md have test cases
- [ ] Tests are deterministic (no randomness)
- [ ] Tests FAIL initially (Red phase)
- [ ] Mocks/stubs created for external dependencies

### Phase 3: Implementation
- [ ] All tests GREEN
- [ ] Code coverage ≥ 80% for business logic
- [ ] No untested code paths
- [ ] Refactoring completed

### Phase 4: Integration
- [ ] Contract tests passing (both sides)
- [ ] E2E tests passing
- [ ] Manual testing completed
- [ ] Security review completed (if applicable)

### Phase 5: Deployment
- [ ] Feature flag configured
- [ ] Staging deployment successful
- [ ] Monitoring/alerts configured
- [ ] Rollback plan documented

---

## Notes

### Key Decisions

**1. Fix LC3 Transcoding Bug First**
- Root cause: Android < 13 lacks native LC3 codec support via MediaCodec
- Solution: Add fallback transcoder chain - LC3 → fallback to passthrough → Whisper handles raw PCM
- Alternative: Convert LC3 frames using pure Dart implementation (slower but more compatible)
- Decision: Implement fallback chain first, then optimize with pure Dart LC3 decoder if needed

**2. SQLite Over Other Local Databases**
- Options considered: Hive, ObjectBox, Isar, SQLite (sqflite/drift)
- Decision: Use `drift` (type-safe SQLite) for relational queries, migrations, and robustness
- Rationale: Conversations/memories have relational structure, drift provides compile-time query verification

**3. External LLM APIs Directly in Flutter**
- Options: Keep backend as LLM proxy, or call APIs directly from Flutter
- Decision: Call OpenAI/OpenRouter APIs directly from Flutter app
- Rationale: Eliminates backend dependency, users control API keys, simpler architecture
- Trade-off: API keys stored on device (encrypt with flutter_secure_storage)

**4. Graceful Degradation for LLM Features**
- When offline or API keys missing: Show "Configure LLM API" prompt instead of failing
- When API call fails: Cache request, retry when network restored, show cached/partial results
- Users can transcribe and store conversations fully offline, LLM analysis is optional enhancement

### Constraints

- **Android < 13 Codec Support**: LC3 not natively supported, requires fallback transcoding
- **On-Device Whisper Performance**: Tiny model only for acceptable latency (~2-3x real-time on mid-range devices)
- **LLM API Costs**: Users responsible for OpenAI/OpenRouter usage costs
- **No On-Device LLM**: Full LLM models (7B+ params) too large for mobile devices (4-8GB RAM typical)
- **BLE Audio Quality**: Lossy codecs (Opus/LC3) may reduce transcription accuracy vs raw PCM

### Open Questions

1. **LLM Prompt Templates**: Use existing backend prompts or redesign for client-side optimization?
2. **Search Functionality**: Backend uses vector search (embeddings). Offline mode uses full-text search (SQLite FTS5)? Or stub out search entirely?
3. **Existing User Data**: Users with existing backend data will start fresh in offline mode (data migration deferred to future spec)

### Related Work

- **Related Specs:**
  - [001-single-user-transformation](../001-single-user-transformation/) - Removes multi-user complexity, overlaps with offline mode goals
  - [000-remove-1200-minute-limit](../000-remove-1200-minute-limit/) - Removes usage limits, aligns with unlimited offline usage
- **Dependent Features:**
  - WAL (Write-Ahead Log) audio storage system - already implemented, critical for offline audio buffering
  - SharedPreferences caching - already implemented, will be replaced by SQLite for structured data
- **Blocking Issues:**
  - LC3 codec bug on Android < 13 - MUST fix before on-device transcription works
  - SQLite schema design - MUST complete before migrating API calls to local storage

---

## Success Metrics

**How will we measure success?**

- [ ] **Audio Transcoding Success Rate**: 100% of BLE audio frames (Opus/PCM/LC3) successfully transcode to WAV on Android 12 and below
- [ ] **On-Device Transcription Accuracy**: Whisper transcription accuracy ≥ 90% compared to cloud STT baseline (Deepgram/Soniox)
- [ ] **Offline Functionality**: App creates conversations, stores memories, and transcribes audio with zero backend API calls
- [ ] **LLM Integration Success**: OpenAI/OpenRouter API calls succeed ≥ 95% when network available and API keys configured
- [ ] **Local Database Performance**: Conversation/memory queries return results in < 100ms for datasets up to 10,000 records
- [ ] **Zero Backend Dependency**: App installs, configures, and operates fully offline on fresh device without any backend setup
- [ ] **Graceful Degradation**: LLM features (summaries, action items) show clear "Configure API" prompt when offline/unconfigured, no crashes
- [ ] **Battery Impact**: On-device Whisper transcription adds < 15% battery drain compared to cloud STT during 1-hour recording session

---

## Review Checklist (Before Approval)

- [ ] DESIGN.md reviewed and approved
- [ ] PLAN.md reviewed and approved
- [ ] TEST.md reviewed and approved
- [ ] All contracts defined and tested
- [ ] No forbidden cross-context dependencies
- [ ] Security review completed (if applicable)
- [ ] Performance benchmarks met
- [ ] Documentation updated

---

**Document Status**: Draft | Under Review | Approved
**Reviewers**: [Names]
**Last Updated**: 2026-01-05
