# SDD + TDD Execution Checklist for Omi

**Purpose:** Quick reference for developers and AI agents to enforce strict SDD + TDD practices in the Omi project.

---

## Pre-Implementation Checklist

Before writing ANY production code:

- [ ] **Read DESIGN.md** - Understand contracts, scenarios, and bounded context boundaries
- [ ] **Read PLAN.md** - Understand TDD workflow and scaffolding phases
- [ ] **Read TEST.md** - Understand test requirements and coverage expectations
- [ ] **Read README.md** - Understand context responsibilities and forbidden connections
- [ ] **Identify bounded context** - Which context(s) does this feature belong to?
- [ ] **Check for forbidden connections** - Am I crossing context boundaries illegally?

---

## Bounded Context Validation

**FORBIDDEN CONNECTIONS (Never Allowed):**

```
❌ Firmware → Backend (MUST go through Mobile Client)
❌ Firmware → AI Pipeline (MUST go through Backend)
❌ Mobile Client → Backend Database (MUST use APIs only)
❌ Mobile Client → AI Pipeline (MUST go through Backend)
❌ AI Pipeline → Conversation State (READ-ONLY, no direct writes)
```

**ALLOWED CONNECTIONS (Via Contracts Only):**

```
✅ Firmware → Mobile Client (via BLE contract)
✅ Mobile Client → Backend (via REST/WebSocket contracts)
✅ Backend → AI Pipeline (via STT/LLM contracts)
✅ Backend → Persistent Storage (Backend owns the data)
```

**Question to ask yourself:** "Am I crossing a context boundary without a contract?"

---

## Contract-First Development

Before implementing ANY cross-context feature:

- [ ] **Define contract in DESIGN.md** - Document the interface specification
- [ ] **Specify message formats** - JSON schemas, data types, field names
- [ ] **Define error codes** - Standard error format and retry policies
- [ ] **Document contract rules** - e.g., "Client MUST handle 404 gracefully"
- [ ] **Write contract tests** - Both producer and consumer tests
- [ ] **Get contract reviewed** - Another developer approves the contract

**Remember:** Contracts are IMMUTABLE once deployed. Breaking changes require versioning.

---

## TDD Workflow (Red → Green → Refactor)

**MANDATORY ORDER (No Exceptions):**

### Step 1: RED (Write Failing Test)

```bash
# Example: Backend conversation creation
pytest backend/tests/test_conversation.py::test_create_conversation_with_valid_data

# Output should be: FAILED (expected behavior not implemented yet)
```

**Checklist:**
- [ ] Test matches a scenario from DESIGN.md
- [ ] Test is deterministic (no randomness, no external dependencies)
- [ ] Test uses mocks for all external dependencies
- [ ] Test FAILS for the right reason (not due to syntax errors)

---

### Step 2: GREEN (Minimal Implementation)

**Goal:** Make the test pass with the LEAST code possible.

```python
# Minimal implementation (hardcoded is OK initially)
def create_conversation(user_id: str):
    return {"id": "test-123", "user_id": user_id}
```

**Checklist:**
- [ ] Test now PASSES
- [ ] Implementation is MINIMAL (even if ugly/hardcoded)
- [ ] No "extra" features beyond what the test requires
- [ ] All tests still passing (no regressions)

**Remember:** It's OK if the code is ugly at this stage. That's what refactoring is for.

---

### Step 3: REFACTOR (Clean Up)

**Goal:** Improve code quality while keeping ALL tests green.

```python
# Refactored implementation (proper design)
def create_conversation(user_id: str):
    conversation = Conversation(user_id=user_id)
    conversation_repository.save(conversation)
    return conversation.to_dict()
```

**Checklist:**
- [ ] Tests still passing (run after EVERY change)
- [ ] Code follows project style guide
- [ ] No duplicate code (DRY principle)
- [ ] Clear variable names, no abbreviations
- [ ] Separation of concerns (domain, application, infrastructure)

**FORBIDDEN:**
- ❌ NO adding new features during refactoring
- ❌ NO changing test expectations to match buggy code
- ❌ NO refactoring without green tests

---

### Step 4: REPEAT

- [ ] Pick next scenario from DESIGN.md
- [ ] Write failing test (RED)
- [ ] Minimal implementation (GREEN)
- [ ] Refactor (REFACTOR)
- [ ] Commit with test + implementation

---

## Test Organization Checklist

### Unit Tests (Most Important)

**For EACH bounded context:**

- [ ] **Firmware** (`omi/firmware/test/`)
  - [ ] Audio capture logic (mocked mic)
  - [ ] Codec encoding (fixed input → fixed output)
  - [ ] BLE framing (byte-level validation)
  - [ ] Battery state machine (state transitions)
  - [ ] SD card write logic (mocked file system)

- [ ] **Mobile Client** (`app/test/`)
  - [ ] BLE connection state machine (mocked adapter)
  - [ ] Audio buffering logic (in-memory buffers)
  - [ ] WebSocket reconnection (mocked socket)
  - [ ] Conversation UI state (ViewModels only)
  - [ ] Offline queue management (mocked storage)

- [ ] **Backend** (`backend/tests/`)
  - [ ] Conversation domain logic (pure functions)
  - [ ] Transcript validation (schema checks)
  - [ ] Permission checks (authorization logic)
  - [ ] API request validation (Pydantic schemas)
  - [ ] WebSocket routing (mocked connections)

- [ ] **AI Pipeline** (`backend/tests/ai/`)
  - [ ] STT with FIXED audio → FIXED transcript
  - [ ] LLM with FIXED transcript → FIXED output
  - [ ] Embeddings with FIXED text → FIXED vector
  - [ ] Speaker diarization (algorithm only)

**Coverage target:** 80%+ for business logic

---

### Contract Tests (Critical)

**For EACH cross-context boundary:**

- [ ] **BLE Protocol (Firmware ↔ Mobile)**
  - [ ] Producer test (Firmware): Valid frame format
  - [ ] Consumer test (Mobile): Parses all valid frames

- [ ] **WebSocket (Mobile ↔ Backend)**
  - [ ] Producer test (Mobile): Valid message format
  - [ ] Consumer test (Backend): Parses all valid messages

- [ ] **REST API (Mobile ↔ Backend)**
  - [ ] OpenAPI validation (Backend): Response matches schema
  - [ ] Client test (Mobile): Handles all response codes

- [ ] **AI Services (Backend ↔ AI)**
  - [ ] Input validation (Backend): Valid STT/LLM requests
  - [ ] Output validation (AI): Returns valid format

**If ANY contract test fails → contract is broken → must fix immediately**

---

### Integration Tests

- [ ] Components within SAME context working together
- [ ] Data flow: domain → application → infrastructure
- [ ] Error propagation
- [ ] Still mock external contexts

---

### E2E Tests (Sparingly)

- [ ] Happy path: Device → Mobile → Backend → AI → Mobile
- [ ] Offline path: SD card sync
- [ ] Error recovery: Network failure → reconnect
- [ ] Multi-device: Two devices in same conversation

**E2E tests are EXPENSIVE. Only a few critical user journeys.**

---

## Determinism Requirements

**ALL unit tests MUST be deterministic (100% reproducible).**

**FORBIDDEN:**
- ❌ NO real network calls (mock HTTP clients)
- ❌ NO real database queries (use in-memory test doubles)
- ❌ NO real file system access (use in-memory buffers)
- ❌ NO randomness (fixed seeds if random needed)
- ❌ NO system time dependencies (inject time provider)
- ❌ NO real AI API calls (use canned responses)

**ALLOWED:**
- ✅ Mock objects (Moq, unittest.mock, mockito)
- ✅ In-memory databases (fakeredis, in-memory dict)
- ✅ Fixed test fixtures (WAV files, JSON responses)
- ✅ Dependency injection (pass mocks to constructors)

**If a test is flaky (fails intermittently):**
1. Mark as `@pytest.mark.flaky` immediately
2. Investigate within 1 sprint
3. Fix or DELETE (no permanent flaky tests)

---

## Scaffolding Phase Checklist

**BEFORE implementing ANY business logic:**

### Phase 1: Structure Only (No Logic)

- [ ] Create folder structure matching bounded contexts
- [ ] Define interfaces (no implementations)
- [ ] Create empty domain models (no behavior yet)
- [ ] Set up test folders
- [ ] Project compiles/builds successfully (with empty implementations)

**Success criteria:** Zero business logic, everything compiles, zero tests.

---

### Phase 2: Tests First

- [ ] All scenarios from DESIGN.md have test cases
- [ ] Tests are deterministic
- [ ] Tests FAIL initially (RED phase)
- [ ] Mocks created for all external dependencies

**Success criteria:** All tests exist and FAIL, 0% code coverage.

---

### Phase 3: TDD Loop

- [ ] Implement scenarios one at a time (Red → Green → Refactor)
- [ ] Code coverage increases with each iteration
- [ ] All tests GREEN before moving to next scenario
- [ ] Refactoring completed without breaking tests

**Success criteria:** All scenarios implemented, 80%+ coverage, all tests GREEN.

---

## Code Review Checklist

**Before submitting PR:**

- [ ] All tests passing (unit, integration, contract)
- [ ] Code coverage ≥ 80% for new code
- [ ] No flaky tests
- [ ] No forbidden cross-context dependencies
- [ ] Contracts defined for all cross-context communication
- [ ] DESIGN.md updated (if architecture changed)
- [ ] PLAN.md updated (if phases changed)
- [ ] TEST.md updated (if test strategy changed)
- [ ] No TODO comments (convert to issues)
- [ ] Security review completed (if touching auth/data)

---

## Deployment Checklist

**Before deploying to staging:**

- [ ] All tests passing in CI/CD
- [ ] Contract tests passing against staging
- [ ] Smoke tests passing
- [ ] Monitoring/alerts configured
- [ ] Feature flag configured (if applicable)
- [ ] Rollback plan documented

**Before deploying to production:**

- [ ] Staging validation complete
- [ ] Manual QA completed
- [ ] Performance benchmarks met
- [ ] Security review passed
- [ ] Gradual rollout plan (1% → 10% → 100%)
- [ ] Rollback trigger defined

---

## Common Anti-Patterns to Avoid

**❌ ANTI-PATTERN 1: Writing code before tests**
```python
# BAD: Implemented feature first
def create_conversation():
    # ... 100 lines of code ...
    pass

# GOOD: Test first
def test_create_conversation():
    result = create_conversation()
    assert result.id is not None
```

**❌ ANTI-PATTERN 2: Cross-context shortcuts**
```python
# BAD: Mobile app accessing backend database directly
firestore.collection("conversations").get()

# GOOD: Mobile app using API contract
api_client.get_conversations()
```

**❌ ANTI-PATTERN 3: Non-deterministic tests**
```python
# BAD: Test depends on system time
assert conversation.created_at == datetime.now()

# GOOD: Inject time provider
time_provider.set_now(datetime(2026, 1, 1))
assert conversation.created_at == datetime(2026, 1, 1)
```

**❌ ANTI-PATTERN 4: Testing implementation details**
```python
# BAD: Testing internal state
assert conversation._internal_buffer is not None

# GOOD: Testing public behavior
assert conversation.get_segments() == expected_segments
```

**❌ ANTI-PATTERN 5: Skipping RED phase**
```python
# BAD: Test passes immediately (never saw it fail)
def test_feature():
    result = feature()
    assert result == expected  # Passes on first run

# GOOD: Verify test fails first, then implement
# Run test → FAIL → Implement → GREEN
```

---

## Quick Reference: Commands

### Run Tests (Local)

```bash
# Backend (Python)
cd backend
pytest                              # All tests
pytest backend/tests/               # Specific folder
pytest --cov=backend --cov-report=html  # With coverage

# Mobile (Flutter)
cd app
flutter test                        # All tests
flutter test test/specific_test.dart  # Specific test
flutter test --coverage             # With coverage

# Firmware (C - if using Zephyr test framework)
cd omi/firmware
west build -t run                   # Run tests
```

### Generate Coverage Reports

```bash
# Backend
pytest --cov=backend --cov-report=html
open htmlcov/index.html

# Mobile
flutter test --coverage
genhtml coverage/lcov.info -o coverage/html
open coverage/html/index.html
```

### Run Contract Tests

```bash
# Run all contract tests (both producer and consumer)
pytest backend/tests/contracts/
flutter test app/test/contracts/
```

---

## Emergency Procedures

### If Tests Are Failing in CI/CD

1. **DO NOT merge** until tests are green
2. Run tests locally to reproduce
3. Fix failing tests (never skip tests)
4. If test is flaky, mark and investigate
5. If breaking change detected, update contracts

### If Cross-Context Coupling Detected

1. **STOP development immediately**
2. Identify the forbidden dependency
3. Define proper contract in DESIGN.md
4. Refactor to use contract (with tests)
5. Review by architecture team

### If Coverage Drops Below 80%

1. **BLOCK PR** until coverage restored
2. Identify untested code paths
3. Write missing tests (Red → Green → Refactor)
4. Verify coverage with local report
5. Commit tests with implementation

---

## Resources

- **Lean-Spec Templates:** [.lean-spec/templates/](.lean-spec/templates/)
- **Bounded Context Map:** See DESIGN.md Section 2
- **Contract Specifications:** See DESIGN.md Section 4
- **Test Pyramid:** See TEST.md Section 1

---

**Remember:**

> "Tests first, always. Contracts define boundaries. Context isolation is non-negotiable."

---

**Document Version:** 1.0
**Last Updated:** 2026-01-01
