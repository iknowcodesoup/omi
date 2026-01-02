# Test: {name}

> Part of [{name}](README.md)
> **TDD Enforcement**: Write tests BEFORE implementation (Red → Green → Refactor)

---

## Testing Strategy

**Overall Approach:**

1. **Scenario-based testing**: Every test maps to a scenario in DESIGN.md
2. **Deterministic only**: No flaky tests, no randomness, no external dependencies in unit tests
3. **Narrow tests first**: Test each bounded context in isolation
4. **Contract tests**: Validate both sides of every boundary
5. **E2E tests last**: Full system validation after all unit tests pass

**Test Pyramid:**

```
        /\
       /E2E\       <-- Few (critical user journeys)
      /------\
     /Contract\    <-- Some (every boundary)
    /----------\
   / Integration\ <-- More (cross-component)
  /--------------\
 /   Unit Tests   \ <-- Most (every function, 80%+ coverage)
/------------------\
```

---

## Scenario Mapping

> Every scenario from DESIGN.md MUST have corresponding tests

| Scenario (from DESIGN.md) | Test File | Test Function | Status |
|---------------------------|-----------|---------------|--------|
| Scenario 1: [Name] | `test_scenario_1.py` | `test_scenario_1_happy_path()` | [ ] |
| Scenario 2: [Name] | `test_scenario_2.py` | `test_scenario_2_error_case()` | [ ] |
| Scenario 3: [Name] | `test_scenario_3.py` | `test_scenario_3_edge_case()` | [ ] |

---

## Unit Tests (Isolated, No External Dependencies)

### Scope

**What we're testing:**
- Domain logic (business rules)
- State transitions
- Data validation
- Error handling
- Edge cases

**What we're NOT testing:**
- External APIs (mocked)
- Database operations (mocked)
- Network calls (mocked)
- File system (mocked)
- Hardware (mocked)

### Test Organization (By Bounded Context)

#### Firmware Tests (`omi/firmware/test/`)

**Files:**
- `test_audio_capture.c` - Audio capture logic
- `test_codec.c` - Opus encoding/decoding
- `test_ble_framing.c` - BLE frame formatting
- `test_battery.c` - Battery state machine
- `test_sd_card.c` - SD card write logic

**Example Test:**
```c
// test_audio_capture.c
void test_capture_creates_opus_frames(void) {
    // ARRANGE
    uint8_t mock_audio[640] = {0}; // 20ms at 16kHz PCM16
    mic_interface_mock_set_data(mock_audio, 640);

    // ACT
    audio_frame_t *frame = audio_capture();

    // ASSERT
    assert_not_null(frame);
    assert_equal(frame->codec, CODEC_OPUS);
    assert_equal(frame->length, 320); // Opus compressed size
}
```

**Mocking Strategy:**
- Mock mic interface (no real hardware)
- Mock BLE radio (no real transmission)
- Mock SD card (in-memory buffer)

---

#### Mobile Client Tests (`app/test/`)

**Files:**
- `test_ble_connection.dart` - BLE state machine
- `test_audio_buffer.dart` - Audio buffering logic
- `test_websocket_reconnection.dart` - Reconnection logic
- `test_conversation_viewmodel.dart` - UI state
- `test_offline_queue.dart` - Offline queue management

**Example Test:**
```dart
// test_ble_connection.dart
test('BLE connection retries on failure', () async {
  // ARRANGE
  final mockBleAdapter = MockBleAdapter();
  when(mockBleAdapter.connect(any))
      .thenThrow(BleConnectionException());
  final connectionService = BleConnectionService(mockBleAdapter);

  // ACT
  await connectionService.connect(deviceId);
  await Future.delayed(Duration(seconds: 2)); // Wait for retry

  // ASSERT
  verify(mockBleAdapter.connect(deviceId)).called(2); // Initial + retry
});
```

**Mocking Strategy:**
- Mock flutter_blue_plus (no real BLE)
- Mock WebSocket client (no real network)
- Mock SharedPreferences (in-memory storage)
- Use fake data generators for models

---

#### Backend Tests (`backend/tests/`)

**Files:**
- `test_conversation_domain.py` - Conversation entity logic
- `test_transcript_validation.py` - Segment validation
- `test_permissions.py` - Authorization logic
- `test_api_schemas.py` - Pydantic schema validation
- `test_websocket_routing.py` - WebSocket message routing

**Example Test:**
```python
# test_conversation_domain.py
def test_conversation_finalization_generates_structured_data():
    # ARRANGE
    conversation = Conversation(
        user_id="user123",
        segments=[
            TranscriptSegment(text="Hello", speaker="SPEAKER_00", start=0.0, end=1.0)
        ]
    )

    # ACT
    conversation.finalize()

    # ASSERT
    assert conversation.status == ConversationStatus.COMPLETED
    assert conversation.structured is not None
    assert conversation.structured.title != ""
```

**Mocking Strategy:**
- Mock Firestore (in-memory dict: `{"conversations": {}}`)
- Mock Redis (fakeredis library)
- Mock STT/LLM services (fixed responses)
- Use pytest fixtures for test data

---

#### AI Pipeline Tests (`backend/tests/ai/`)

**Files:**
- `test_stt_interface.py` - STT service interface
- `test_llm_processing.py` - LLM structured output
- `test_embeddings.py` - Vector generation
- `test_speaker_diarization.py` - Speaker identification

**Example Test:**
```python
# test_stt_interface.py
def test_stt_returns_valid_segments():
    # ARRANGE
    mock_stt = MockSTTService()
    mock_stt.set_response([
        TranscriptSegment(text="Test", speaker="SPEAKER_00", start=0.0, end=1.0)
    ])
    audio_data = b'\x00' * 640  # Fixed audio sample

    # ACT
    segments = mock_stt.transcribe(audio_data, language="en")

    # ASSERT
    assert len(segments) == 1
    assert segments[0].text == "Test"
    assert segments[0].start < segments[0].end
```

**Determinism Requirements:**
- ❌ NO calls to real OpenAI/Deepgram APIs
- ❌ NO randomness in outputs
- ✅ Use fixed input → fixed output
- ✅ Validate output schema, not content quality

---

### Key Unit Test Cases (Template)

**For EACH scenario from DESIGN.md:**

#### Scenario 1: [Happy Path Name]

```python
# Firmware
def test_scenario_1_firmware():
    """Test: [Gherkin scenario copied from DESIGN.md]"""
    # ARRANGE
    ...
    # ACT
    ...
    # ASSERT
    ...

# Mobile Client
def test_scenario_1_mobile():
    """Test: [Gherkin scenario copied from DESIGN.md]"""
    ...

# Backend
def test_scenario_1_backend():
    """Test: [Gherkin scenario copied from DESIGN.md]"""
    ...

# AI Pipeline
def test_scenario_1_ai():
    """Test: [Gherkin scenario copied from DESIGN.md]"""
    ...
```

#### Scenario 2: [Error Case Name]

```python
# Test error handling for each context
def test_scenario_2_firmware_error():
    """Test: [Gherkin error scenario]"""
    ...

def test_scenario_2_mobile_error():
    ...

def test_scenario_2_backend_error():
    ...

def test_scenario_2_ai_error():
    ...
```

#### Scenario 3: [Edge Case Name]

```python
# Test edge cases for each context
def test_scenario_3_firmware_edge():
    """Test: [Gherkin edge case scenario]"""
    ...
```

---

## Integration Tests (Cross-Component, Same Context)

### Scope

**What we're testing:**
- Components within the same bounded context working together
- Data flow between layers (domain → application → infrastructure)
- Error propagation
- Transaction boundaries

**Still mocked:**
- External APIs (other bounded contexts)
- Real databases (use test doubles)

### Backend Integration Tests

**Files:**
- `test_conversation_creation_flow.py` - Full conversation lifecycle
- `test_websocket_handler.py` - WebSocket → service → repository
- `test_app_execution.py` - Plugin orchestration

**Example:**
```python
# test_conversation_creation_flow.py
async def test_create_and_finalize_conversation():
    # ARRANGE
    mock_db = InMemoryDatabase()
    mock_llm = MockLLMService()
    conversation_service = ConversationService(db=mock_db, llm=mock_llm)

    # ACT
    conversation_id = await conversation_service.create_conversation("user123")
    await conversation_service.add_segment(conversation_id, segment)
    await conversation_service.finalize_conversation(conversation_id)

    # ASSERT
    conversation = await mock_db.get_conversation(conversation_id)
    assert conversation.status == ConversationStatus.COMPLETED
    assert conversation.structured is not None
```

---

## Contract Tests (Cross-Context, Both Sides)

### Scope

**What we're testing:**
- Producer side: Outputs match contract schema
- Consumer side: Handles all valid contract messages
- Both sides: Error handling for invalid messages

**Contract Test Matrix:**

| Contract | Producer Test | Consumer Test | Status |
|----------|--------------|---------------|--------|
| BLE Protocol (Firmware → Mobile) | `test_ble_producer.c` | `test_ble_consumer.dart` | [ ] |
| WebSocket Audio (Mobile → Backend) | `test_ws_producer.dart` | `test_ws_consumer.py` | [ ] |
| REST API (Mobile → Backend) | `test_api_client.dart` | `test_api_schema.py` | [ ] |
| STT Service (Backend → AI) | `test_stt_input.py` | `test_stt_output.py` | [ ] |
| LLM Service (Backend → AI) | `test_llm_input.py` | `test_llm_output.py` | [ ] |

### BLE Contract Tests

**Producer Test (Firmware):**
```c
// firmware/test/test_ble_contract_producer.c
void test_ble_frames_match_contract(void) {
    audio_frame_t *frame = create_audio_frame(CODEC_OPUS, test_data, 320);

    // Validate against BLE contract from DESIGN.md
    assert_equal(frame->header.codec, CODEC_OPUS);
    assert_equal(frame->header.sequence_num, expected_seq);
    assert_true(frame->payload_length <= 320);
}
```

**Consumer Test (Mobile):**
```dart
// app/test/test_ble_contract_consumer.dart
test('Mobile parses all valid BLE frame types', () {
  final validFrames = [
    createOpusFrame(),
    createPCM16Frame(),
    createPCM8Frame(),
  ];

  for (final frameBytes in validFrames) {
    final frame = BleFrame.parse(frameBytes);
    expect(frame.isValid, isTrue);
  }
});
```

### WebSocket Contract Tests

**Producer Test (Mobile):**
```dart
// app/test/test_websocket_contract_producer.dart
test('Mobile sends valid WebSocket messages', () {
  final message = AudioMessage(data: base64Audio);
  final json = message.toJson();

  // Validate against WebSocket contract from DESIGN.md
  expect(json['type'], equals('audio'));
  expect(json['data'], isNotEmpty);
});
```

**Consumer Test (Backend):**
```python
# backend/tests/test_websocket_contract_consumer.py
async def test_backend_parses_all_valid_websocket_messages():
    valid_messages = [
        {"type": "audio", "data": "base64data"},
        {"type": "ping"},
        {"type": "close"}
    ]

    for msg in valid_messages:
        parsed = parse_websocket_message(msg)
        assert parsed is not None
```

---

## End-to-End Tests (Full System)

### Scope

**What we're testing:**
- Complete user journeys across all bounded contexts
- Real integrations (with test environments)
- Performance under realistic conditions

**Test Environment:**
- Real BLE connection (test device or simulator)
- Real WebSocket connection (test backend)
- Real Firebase (test project)
- Mock AI services (deterministic, fast)

### E2E Test Scenarios

#### E2E-1: Happy Path Conversation

```python
# e2e/test_conversation_flow.py
async def test_full_conversation_flow():
    """
    E2E Test: Device → Mobile → Backend → AI → Mobile

    Steps:
    1. Firmware captures audio and sends via BLE
    2. Mobile receives audio and streams to backend
    3. Backend transcribes and returns segments
    4. Mobile displays transcript in real-time
    5. User finishes conversation
    6. Backend processes with LLM
    7. Mobile displays structured summary
    """
    # ARRANGE
    test_device = await connect_test_device()
    mobile_app = await launch_mobile_app(test_backend_url)

    # ACT
    await test_device.start_recording()
    await test_device.play_audio("test_audio.wav")
    await mobile_app.wait_for_transcript()
    await mobile_app.finish_conversation()

    # ASSERT
    conversation = await mobile_app.get_displayed_conversation()
    assert conversation.transcript is not None
    assert conversation.structured.title != ""
    assert len(conversation.transcript_segments) > 0
```

#### E2E-2: Offline SD Card Sync

```python
async def test_offline_sd_card_sync():
    """
    E2E Test: Offline recording → Sync → Processing

    Steps:
    1. Device disconnected from mobile
    2. Firmware records to SD card
    3. Device reconnects
    4. User triggers sync
    5. Files uploaded and processed
    """
    # ARRANGE
    test_device = await connect_test_device()
    await test_device.disconnect_bluetooth()

    # ACT
    await test_device.record_offline("offline_audio.wav")
    await test_device.reconnect_bluetooth()
    await mobile_app.sync_offline_conversations()

    # ASSERT
    conversations = await mobile_app.get_synced_conversations()
    assert len(conversations) == 1
    assert conversations[0].source == "omi"
```

---

## Performance Tests

### Requirements

**Latency:**
- BLE transmission: < 100ms per frame
- WebSocket round-trip: < 500ms
- Conversation creation: < 2s
- LLM processing: < 30s

**Throughput:**
- Audio streaming: 16kbps sustained
- Concurrent users: 100+ simultaneous conversations

### Test Scenarios

#### Performance-1: Audio Streaming Latency

```python
def test_audio_streaming_latency():
    """Measure end-to-end latency: Device audio → Backend transcript"""
    # ARRANGE
    start_time = time.time()

    # ACT
    await device.capture_audio()
    await wait_for_transcript_event()

    # ASSERT
    latency = time.time() - start_time
    assert latency < 2.0  # 2 second max
```

#### Performance-2: Concurrent Conversations

```python
async def test_concurrent_conversations():
    """Load test: 100 concurrent conversations"""
    conversations = await asyncio.gather(*[
        create_conversation(f"user{i}") for i in range(100)
    ])

    assert len(conversations) == 100
    assert all(c.status == "in_progress" for c in conversations)
```

---

## Security Tests

### Security Checks

- [ ] **Authentication**: All API calls require valid Firebase token
- [ ] **Authorization**: Users can only access their own conversations
- [ ] **Input Validation**: All inputs sanitized (prevent injection)
- [ ] **Output Encoding**: Prevent XSS in transcript display
- [ ] **Rate Limiting**: API rate limits enforced
- [ ] **Audit Logging**: All sensitive actions logged
- [ ] **PII Handling**: Audio/transcript data encrypted at rest
- [ ] **Secrets Management**: No API keys in code

### Security Test Cases

#### Security-1: Authorization Tests

```python
def test_user_cannot_access_other_user_conversations():
    # ARRANGE
    user1_token = get_auth_token("user1")
    user2_conversation = create_conversation("user2")

    # ACT
    response = api_client.get(
        f"/v1/conversations/{user2_conversation.id}",
        headers={"Authorization": f"Bearer {user1_token}"}
    )

    # ASSERT
    assert response.status_code == 403  # Forbidden
```

#### Security-2: Input Validation

```python
def test_api_rejects_invalid_conversation_data():
    # ARRANGE
    malicious_input = {
        "source": "<script>alert('xss')</script>",  # XSS attempt
        "language": "en' OR '1'='1"  # SQL injection attempt
    }

    # ACT
    response = api_client.post("/v1/conversations", json=malicious_input)

    # ASSERT
    assert response.status_code == 400  # Bad request
```

---

## Acceptance Criteria

**Feature is complete when:**

- [ ] All scenarios from DESIGN.md have passing tests
- [ ] All unit tests pass (Red → Green → Refactor completed)
- [ ] All contract tests pass (both producer and consumer)
- [ ] All E2E tests pass
- [ ] Code coverage ≥ 80% for business logic
- [ ] No flaky tests (100% deterministic)
- [ ] Performance requirements met
- [ ] Security tests pass
- [ ] Manual testing completed (see below)

---

## Test Data & Fixtures

### Test Data Requirements

**Audio Samples:**
- `test_fixtures/audio/opus_320.bin` - Valid Opus frame
- `test_fixtures/audio/pcm16_640.bin` - Valid PCM16 frame
- `test_fixtures/audio/test_conversation.wav` - 30-second conversation

**Transcript Fixtures:**
```json
// test_fixtures/transcripts/valid_segment.json
{
  "text": "Hello world",
  "speaker": "SPEAKER_00",
  "is_user": true,
  "start": 0.0,
  "end": 1.5
}
```

**Conversation Fixtures:**
```python
# test_fixtures/conversations.py
VALID_CONVERSATION = {
    "id": "test-conv-123",
    "user_id": "test-user-456",
    "source": "omi",
    "status": "completed",
    "segments": [VALID_SEGMENT]
}
```

### Test Data Generation

```python
# test_utils/factories.py
class ConversationFactory:
    @staticmethod
    def create(user_id="default", num_segments=3):
        return Conversation(
            id=uuid.uuid4(),
            user_id=user_id,
            segments=[SegmentFactory.create() for _ in range(num_segments)]
        )
```

---

## Manual Testing Checklist

**What requires human verification:**

- [ ] **UI/UX**: Transcript displays correctly in mobile app
- [ ] **UI/UX**: Conversation list updates in real-time
- [ ] **Hardware**: Real device BLE connection stable
- [ ] **Hardware**: SD card sync works with real files
- [ ] **Audio Quality**: Transcription accuracy with real speech
- [ ] **Edge Cases**: App behavior during phone call interruption
- [ ] **Edge Cases**: App behavior when battery dies mid-conversation
- [ ] **Accessibility**: Screen reader compatibility
- [ ] **Localization**: UI displays correctly in all supported languages

---

## Test Maintenance

### Flaky Test Policy

**If a test is flaky (fails intermittently):**

1. Mark as `@pytest.mark.flaky` immediately
2. Investigate root cause within 1 sprint
3. Fix or delete (no permanent flaky tests)

### Coverage Monitoring

**CI/CD Requirements:**
- Minimum coverage: 80% for business logic
- Block PRs that decrease coverage
- Generate coverage reports on every build

### Test Execution

**Local Development:**
```bash
# Run all tests
pytest

# Run specific context
pytest backend/tests/
pytest app/test/

# Run with coverage
pytest --cov=backend --cov-report=html
```

**CI/CD Pipeline:**
```yaml
# .github/workflows/test.yml
- name: Run tests
  run: |
    pytest --cov --cov-fail-under=80
    flutter test --coverage
```

---

**Document Status**: Draft | Under Review | Approved
**Last Updated**: {date}
