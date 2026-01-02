---
status: planned
created: '{date}'
tags: []
priority: medium
---

# {name}

> **Status**: {status} · **Priority**: {priority} · **Created**: {date}
> **SDD + TDD ENFORCED**: Read DESIGN.md → Write tests → Implement

---

## Overview

<!-- What are we solving? Why now? Expected impact? -->

**Problem Statement:**


**Expected Impact:**


**Bounded Context(s):**
- [ ] Firmware (Device)
- [ ] Mobile Client
- [ ] Backend Services
- [ ] AI/ML Pipeline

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

**FORBIDDEN CONNECTIONS:**

```
❌ Firmware → Backend (MUST go through Mobile Client)
❌ Firmware → AI Pipeline (MUST go through Backend)
❌ Mobile Client → Backend Database (MUST use APIs)
❌ Mobile Client → AI Pipeline (MUST go through Backend)
❌ AI Pipeline → Conversation State (READ-ONLY, no writes)
```

**ALLOWED CONNECTIONS:**

```
✅ Firmware → Mobile Client (via BLE contract)
✅ Mobile Client → Backend (via REST/WebSocket contracts)
✅ Backend → AI Pipeline (via STT/LLM contracts)
✅ Backend → Persistent Storage (owns the data)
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

<!-- Brief summary of the spec (2-3 paragraphs max) -->

**What:**


**Why:**


**How:**


---

## Bounded Context Responsibilities

| Context | This Feature's Responsibilities | Out of Scope |
|---------|--------------------------------|--------------|
| **Firmware** | <!-- What firmware MUST do --> | ❌ <!-- What firmware MUST NOT do --> |
| **Mobile Client** | <!-- What mobile MUST do --> | ❌ <!-- What mobile MUST NOT do --> |
| **Backend** | <!-- What backend MUST do --> | ❌ <!-- What backend MUST NOT do --> |
| **AI Pipeline** | <!-- What AI MUST do --> | ❌ <!-- What AI MUST NOT do --> |

---

## Contract Checklist (Before Implementation)

- [ ] BLE protocol contract defined (Firmware ↔ Mobile)
- [ ] WebSocket message contract defined (Mobile ↔ Backend)
- [ ] REST API contract defined (Mobile ↔ Backend)
- [ ] STT service contract defined (Backend ↔ AI)
- [ ] LLM processing contract defined (Backend ↔ AI)
- [ ] Error handling contract defined (all contexts)
- [ ] All contracts have tests on BOTH sides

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

<!-- Key decisions, constraints, open questions -->

### Key Decisions


### Constraints


### Open Questions


### Related Work

- **Related Specs:** [Link to related specs]
- **Dependent Features:** [What depends on this]
- **Blocking Issues:** [What blocks this]

---

## Success Metrics

**How will we measure success?**

- [ ] Metric 1: [e.g., "Conversation creation latency < 2s"]
- [ ] Metric 2: [e.g., "STT accuracy > 95%"]
- [ ] Metric 3: [e.g., "Zero cross-context coupling violations"]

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
**Last Updated**: {date}
