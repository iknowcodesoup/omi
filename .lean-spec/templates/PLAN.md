# Plan: {name}

> Part of [{name}](README.md)
> **TDD Enforcement**: Red → Green → Refactor ONLY

---

## TDD Development Flow

**MANDATORY ORDER:**

1. ✅ Write DESIGN.md (contracts first, no code)
2. ✅ Write TEST.md (scenarios → test cases)
3. ✅ **RED**: Write failing tests
4. ✅ **GREEN**: Minimal implementation to pass tests
5. ✅ **REFACTOR**: Clean up while tests stay green
6. ✅ Repeat

**FORBIDDEN:**
❌ NO production code before tests
❌ NO "testing later" - tests ALWAYS first
❌ NO skipping Red phase
❌ NO refactoring without green tests

---

## Phase 1: Scaffolding (Structure Only, NO Logic)

**Goal**: Create bounded context boundaries with ZERO business logic

**Tasks**:

### Bounded Context Separation

- [ ] **Firmware**: Create separate folder structure
  - [ ] `/src/domain/` - Domain models (empty structs)
  - [ ] `/src/infrastructure/` - BLE, storage (interfaces only)
  - [ ] `/tests/` - Test scaffolding

- [ ] **Mobile Client**: Create layered architecture
  - [ ] `/lib/domain/` - Domain models (empty classes)
  - [ ] `/lib/application/` - Use cases (empty methods)
  - [ ] `/lib/infrastructure/` - BLE, WebSocket (interfaces)
  - [ ] `/lib/presentation/` - UI (empty widgets)
  - [ ] `/test/` - Test scaffolding

- [ ] **Backend**: Create service boundaries
  - [ ] `/domain/` - Entities, value objects (empty classes)
  - [ ] `/application/` - Use cases (empty functions)
  - [ ] `/infrastructure/` - Repositories (interfaces)
  - [ ] `/presentation/` - API routers (empty endpoints)
  - [ ] `/tests/` - Test scaffolding

- [ ] **AI Pipeline**: Create processing stages
  - [ ] `/stt/` - STT interface (no provider logic)
  - [ ] `/llm/` - LLM interface (no prompts)
  - [ ] `/embeddings/` - Embedding interface
  - [ ] `/tests/` - Test scaffolding

**NO shared mutable state:**
- [ ] Each context has isolated data stores
- [ ] No cross-context direct DB access
- [ ] Communication ONLY via contracts (defined in DESIGN.md)

**Dependencies**: DESIGN.md MUST be completed and approved

**Success Criteria**:
- ✅ Folder structure matches bounded contexts
- ✅ All interfaces defined (no implementations)
- ✅ Test folders exist (no tests yet)
- ✅ Zero business logic (only structure)
- ✅ Compiles/builds successfully (empty implementations)

---

## Phase 2: Narrow Tests (Isolated, Deterministic)

**Goal**: Write tests for EACH bounded context in isolation (no integration)

**Tasks**:

### Firmware Tests (No Transport, No Hardware)

- [ ] Test audio capture logic (mocked mic data)
- [ ] Test codec encoding (fixed input → expected output)
- [ ] Test BLE frame formatting (byte-level validation)
- [ ] Test battery state machine (state transitions only)
- [ ] Test SD card write logic (mocked file system)

**NO hardware dependencies:**
- [ ] Mock all hardware interfaces (mic, BLE radio, SD card)
- [ ] Use fixed audio samples (WAV files in test fixtures)
- [ ] Validate state changes, NOT actual I/O

---

### Mobile Client Tests (No Network, No BLE)

- [ ] Test BLE connection state machine (mocked BLE adapter)
- [ ] Test audio buffering logic (in-memory buffers)
- [ ] Test WebSocket reconnection logic (mocked socket)
- [ ] Test conversation UI state (ViewModels only)
- [ ] Test offline queue management (mocked storage)

**NO external dependencies:**
- [ ] Mock BLE adapter (flutter_blue_plus)
- [ ] Mock WebSocket client
- [ ] Mock local storage (SharedPreferences)
- [ ] Use fake data generators

---

### Backend Tests (No Database, No External APIs)

- [ ] Test conversation domain logic (pure functions)
- [ ] Test transcript segment validation (schema checks)
- [ ] Test permission checks (authorization logic)
- [ ] Test API request validation (Pydantic schemas)
- [ ] Test WebSocket message routing (mocked connections)

**NO persistence:**
- [ ] Mock Firebase Firestore (in-memory dict)
- [ ] Mock Redis (in-memory cache)
- [ ] Mock STT/LLM services (fixed responses)
- [ ] Repository pattern with test doubles

---

### AI Pipeline Tests (No Stochastic Inference)

- [ ] Test STT with FIXED audio → FIXED transcript
- [ ] Test LLM with FIXED transcript → FIXED structured output
- [ ] Test embedding with FIXED text → FIXED vector
- [ ] Test speaker diarization logic (algorithm only)

**NO randomness:**
- [ ] Mock OpenAI/Deepgram APIs (canned responses)
- [ ] Use deterministic test fixtures
- [ ] Validate output format (not content quality)
- [ ] Test error handling (timeouts, invalid responses)

**Dependencies**: Phase 1 scaffolding complete, DESIGN.md scenarios defined

**Success Criteria**:
- ✅ All tests FAIL initially (Red phase)
- ✅ No flaky tests (100% deterministic)
- ✅ Each context tested in isolation
- ✅ 0% code coverage (tests exist, no implementation)
- ✅ Test names match scenarios from DESIGN.md

---

## Phase 3: TDD Loop (One Scenario at a Time)

**Goal**: Implement features using strict Red → Green → Refactor

**Process for EACH scenario:**

1. **RED**: Run tests → observe failure
   ```bash
   # Example: Firmware
   pytest tests/test_audio_capture.py::test_capture_creates_opus_frames
   # Output: FAILED (expected frames, got None)
   ```

2. **GREEN**: Write MINIMAL code to pass
   ```python
   # Minimal implementation (may be ugly, that's OK)
   def capture_audio():
       return [b'\x00' * 320]  # Hardcoded, but test passes!
   ```

3. **REFACTOR**: Clean up while tests stay green
   ```python
   # Refactored (proper implementation)
   def capture_audio(mic_interface):
       raw_audio = mic_interface.read(640)  # 20ms at 16kHz
       return opus_encode(raw_audio)
   ```

4. **REPEAT**: Next scenario

**Scenario Implementation Order:**

### Iteration 1: Core Happy Paths
- [ ] Scenario: Device captures audio and streams via BLE
- [ ] Scenario: Mobile app receives audio and sends to backend
- [ ] Scenario: Backend transcribes audio and returns segments
- [ ] Scenario: Backend processes completed conversation

**After each scenario:**
- [ ] Verify tests pass (Green)
- [ ] Commit changes (with test + implementation)
- [ ] Update coverage report

### Iteration 2: Error Handling
- [ ] Scenario: Device offline → queue to SD card
- [ ] Scenario: Backend unavailable → mobile caches audio
- [ ] Scenario: STT service timeout → graceful fallback
- [ ] Scenario: Invalid audio format → return error

### Iteration 3: Edge Cases
- [ ] Scenario: Concurrent conversations from multiple devices
- [ ] Scenario: SD card full → stop recording
- [ ] Scenario: WebSocket disconnects mid-conversation
- [ ] Scenario: User deletes conversation while processing

**Dependencies**: Phase 2 tests written, DESIGN.md scenarios prioritized

**Success Criteria**:
- ✅ One test passes at a time (incremental progress)
- ✅ Code coverage increases with each iteration
- ✅ NO untested code (if it's not tested, delete it)
- ✅ All scenarios from DESIGN.md implemented
- ✅ Refactoring done WITHOUT breaking tests

---

## Phase 4: Contract Testing (Cross-Context Integration)

**Goal**: Validate both sides of every contract boundary

**Contract Test Types:**

### BLE Contract (Firmware ↔ Mobile)

- [ ] **Producer test (Firmware)**: Firmware outputs valid BLE frames
  ```c
  // Test: Firmware emits frames matching spec
  assert(frame.codec == OPUS);
  assert(frame.length == 320);
  ```

- [ ] **Consumer test (Mobile)**: Mobile parses BLE frames correctly
  ```dart
  // Test: Mobile handles all valid frame types
  final frame = BleFrame.parse(validOpusFrame);
  expect(frame.codec, equals(Codec.opus));
  ```

**If tests fail on either side → contract is broken**

---

### WebSocket Contract (Mobile ↔ Backend)

- [ ] **Producer test (Mobile)**: Mobile sends valid WebSocket messages
  ```dart
  final message = AudioMessage(data: base64Audio);
  expect(message.toJson(), matchesSchema(audioMessageSchema));
  ```

- [ ] **Consumer test (Backend)**: Backend parses WebSocket messages
  ```python
  message = parse_websocket_message(valid_audio_message)
  assert message.type == "audio"
  ```

---

### REST API Contract (Mobile ↔ Backend)

- [ ] **OpenAPI validation**: All endpoints match OpenAPI spec
  ```python
  # Backend test: Validate response against schema
  response = client.get("/v1/conversations/123")
  validate(response.json(), ConversationSchema)
  ```

- [ ] **Client test (Mobile)**: Mobile handles all response codes
  ```dart
  // Test 200, 401, 404, 500 responses
  when(apiClient.getConversation("123"))
      .thenThrow(NotFoundException());
  expect(viewModel.error, equals("Conversation not found"));
  ```

---

### AI Pipeline Contract (Backend ↔ AI)

- [ ] **Input validation**: Backend sends valid STT requests
  ```python
  request = STTRequest(audio=valid_audio, language="en")
  assert validate_stt_request(request)
  ```

- [ ] **Output validation**: AI returns valid transcript format
  ```python
  segments = stt_service.transcribe(audio)
  assert all(isinstance(s, TranscriptSegment) for s in segments)
  ```

**Dependencies**: Phase 3 TDD loop complete, contracts defined in DESIGN.md

**Success Criteria**:
- ✅ All contract tests pass on BOTH sides
- ✅ Breaking changes detected immediately
- ✅ API schema validation automated (CI/CD)
- ✅ Mock servers generated from contracts

---

## Phase 5: End-to-End Tests (Full System)

**Goal**: Validate complete user flows across all contexts

**E2E Test Scenarios:**

- [ ] **Happy path**: Device → Mobile → Backend → AI → Mobile (display)
- [ ] **Offline path**: Device (SD card) → Mobile (sync) → Backend
- [ ] **Error recovery**: Network failure → reconnect → resume
- [ ] **Multi-device**: Two devices in same conversation

**E2E Environment:**

- [ ] Real BLE connection (test device or emulator)
- [ ] Real WebSocket connection (test backend)
- [ ] Real Firebase (test project)
- [ ] Mock AI services (fixed responses, fast)

**Dependencies**: Phase 4 contract tests passing

**Success Criteria**:
- ✅ All critical user journeys validated
- ✅ E2E tests run in CI/CD (nightly builds)
- ✅ Test data cleanup automated
- ✅ Performance benchmarks met

---

## Rollout Strategy

### Staging Deployment

**Pre-requisites:**
- [ ] All tests passing (unit, integration, contract, E2E)
- [ ] Code coverage ≥ 80% for business logic
- [ ] Manual QA completed
- [ ] Security review passed (if touching auth/data)

**Deployment:**
1. Deploy backend to staging environment
2. Point test mobile app to staging backend
3. Test with real device (firmware on staging BLE profile)
4. Run smoke tests

**Validation:**
- [ ] All contract tests pass against staging
- [ ] Error monitoring configured (Sentry, etc.)
- [ ] Logs flowing to observability platform

---

### Production Deployment

**Feature Flag Rollout:**

1. **Phase 1 (0%)**: Deploy with feature flag OFF
   - [ ] Backend deployed (new code inactive)
   - [ ] Monitoring dashboards created
   - [ ] Alerts configured

2. **Phase 2 (1%)**: Enable for internal users
   - [ ] Internal team tests feature
   - [ ] Collect feedback
   - [ ] Monitor error rates

3. **Phase 3 (10%)**: Gradual rollout
   - [ ] Enable for 10% of users
   - [ ] Monitor metrics (latency, errors, usage)
   - [ ] A/B test results analyzed

4. **Phase 4 (100%)**: Full rollout
   - [ ] Enable for all users
   - [ ] Monitor for 48 hours
   - [ ] Remove feature flag

**Monitoring Metrics:**
- Error rate (should be < 1%)
- Latency (p95 < 2s)
- User engagement (conversation creation rate)

**Rollback Plan:**

**Trigger**: Error rate > 5% OR critical bug discovered

**Steps**:
1. Disable feature flag immediately (< 1 minute)
2. Verify error rate drops
3. Investigate root cause
4. Fix in development
5. Re-test in staging
6. Retry rollout

---

## Timeline (No Estimates, Just Phases)

> **Note**: No time estimates per SDD principles. Complete each phase before moving to next.

| Phase | Dependencies | Must Complete Before Next Phase |
|-------|--------------|--------------------------------|
| **Phase 1: Scaffolding** | DESIGN.md approved | All folder structures exist, zero logic |
| **Phase 2: Narrow Tests** | Phase 1 complete | All tests written and FAILING |
| **Phase 3: TDD Loop** | Phase 2 complete | All tests GREEN, scenarios implemented |
| **Phase 4: Contract Tests** | Phase 3 complete | All contracts validated both sides |
| **Phase 5: E2E Tests** | Phase 4 complete | Critical user journeys passing |
| **Staging** | Phase 5 complete | Smoke tests passing |
| **Production** | Staging validation | Gradual rollout to 100% |

---

## Risks & Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|-----------|------------|
| **Breaking changes to contracts** | High (breaks clients) | Medium | Contract tests in CI/CD, versioned APIs |
| **Flaky tests** | Medium (blocks deployment) | High | Deterministic tests only, no real network/DB |
| **AI service costs spike** | Medium (budget overrun) | Low | Mock AI in tests, cache embeddings in prod |
| **BLE compatibility issues** | High (device doesn't work) | Medium | Test with real devices, maintain N-1 firmware support |
| **Test coverage drops** | Medium (regression bugs) | Medium | Enforce 80% coverage in CI/CD, block PRs |
| **Cross-context coupling** | High (breaks architecture) | High | Automated dependency analysis, code reviews |

---

## Continuous Improvement

### Post-Launch

- [ ] Weekly architecture review (check for coupling violations)
- [ ] Monthly test health check (flaky tests, coverage gaps)
- [ ] Quarterly refactoring sprint (pay down technical debt)

### Metrics to Track

- Test coverage % (target: 80%+)
- Contract test failures (target: 0)
- Deployment frequency (increase over time)
- Mean time to recovery (decrease over time)

---

**Document Status**: Draft | Under Review | Approved
**Last Updated**: {date}
