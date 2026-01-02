# Design: {name}

> Part of [{name}](README.md)
> **SDD + TDD Enforcement**: This spec MUST define contracts before implementation

---

## 1. Goals & Non-Goals

### Goals
<!-- What MUST this feature accomplish? Be specific. -->

-

### Non-Goals
<!-- What is explicitly OUT OF SCOPE? Critical for bounded context separation. -->

❌ **No cross-layer shortcuts**
- Example: Mobile client MUST NOT access backend database directly
- Example: Firmware MUST NOT communicate with AI pipeline

❌ **No implicit behavior**
- Example: No automatic background sync without user trigger
- Example: No speculative AI features outside defined pipelines

❌ **No shared mutable state**
- Example: Each bounded context owns its data
- Example: Communication only through contracts

---

## 2. Bounded Context Mapping

**Which bounded context(s) does this feature belong to?**

- [ ] Firmware (Device)
- [ ] Mobile Client
- [ ] Backend Services
- [ ] AI/ML Pipeline

**Context boundaries:**

```mermaid
graph LR
    A[Context A] -->|Contract| B[Context B]

    %% Add your contexts here
    %% Use --> for ALLOWED connections
    %% Use -.X.- for FORBIDDEN connections
```

**Forbidden connections:**

```
Context X -.X.- Context Y (Reason: ...)
```

---

## 3. Architecture

### System Components

<!-- High-level components within this bounded context -->

```mermaid
graph TD
    %% Define your components
    %% Show data flow
    %% Mark contract boundaries
```

### Data Flow

**Primary Flow:**

```mermaid
sequenceDiagram
    participant A as Component A
    participant B as Component B

    A->>B: Request
    B-->>A: Response
```

**Error Scenarios:**

```mermaid
sequenceDiagram
    participant A as Component A
    participant B as Component B

    A->>B: Request
    B-->>A: Error Response
    Note over A: Handle gracefully
```

---

## 4. Contract Definitions

> **CRITICAL**: Define ALL contracts BEFORE implementation
> Contracts are versioned, immutable interfaces between contexts

### 4.1 API Contracts (if applicable)

**REST API:**

```yaml
# OpenAPI 3.1 specification
paths:
  /resource:
    get:
      summary: Description
      parameters:
        - name: param
          in: query
          schema:
            type: string
      responses:
        200:
          description: Success
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Resource'
```

**Contract Rules:**

1. Rule 1 (e.g., "Client MUST handle 404 gracefully")
2. Rule 2 (e.g., "Server MUST respond within 5 seconds")
3. Rule 3 (e.g., "All timestamps in ISO 8601 format")

---

### 4.2 Message Contracts (if applicable)

**WebSocket / Event Bus:**

```typescript
// Message type definition
interface MessageType {
  type: "event_name";
  data: {
    field: string;
  };
}
```

**Contract Rules:**

1. Rule 1 (e.g., "Messages MUST be valid JSON")
2. Rule 2 (e.g., "Client MUST acknowledge within 1 second")

---

### 4.3 Data Contracts

**Domain Models:**

```typescript
// Use TypeScript-style notation for language-agnostic schemas
interface EntityName {
  id: string;           // UUID v4
  created_at: string;   // ISO 8601
  field_name: string;
}
```

**Invariants:**

- `id` MUST be unique across all instances
- `created_at` MUST be immutable
- `field_name` MUST NOT exceed 255 characters

---

### 4.4 Error Contract

**Standard Error Format:**

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {},
    "retry_after": null  // seconds, if applicable
  }
}
```

**Error Codes:**

| Code | Meaning | Retry? |
|------|---------|--------|
| `INVALID_REQUEST` | Schema validation failed | No |
| `SERVICE_UNAVAILABLE` | Temporary outage | Yes (exponential backoff) |

---

## 5. Domain Scenarios (Gherkin)

> Write scenarios BEFORE implementation to drive TDD

### Scenario 1: [Happy Path]

```gherkin
Given [initial state]
  And [precondition]
When [action]
Then [expected outcome]
  And [side effect]
```

**Forbidden:**
❌ [What MUST NOT happen]

---

### Scenario 2: [Error Case]

```gherkin
Given [initial state]
When [error condition]
Then [graceful handling]
  And [error is logged]
  And [user is notified]
```

**Forbidden:**
❌ [What MUST NOT happen during error handling]

---

### Scenario 3: [Edge Case]

```gherkin
Given [unusual state]
When [edge condition]
Then [system behavior]
```

---

## 6. Technical Approach

### Technology Stack

| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| Example | Python | 3.11+ | Type safety |

### Design Patterns

- **Pattern 1**: [Why we're using it]
- **Pattern 2**: [Why we're using it]

### Testing Strategy

- **Unit Tests**: Test domain logic in isolation (80%+ coverage)
- **Integration Tests**: Test contract boundaries
- **Contract Tests**: Validate both sides of API contracts
- **E2E Tests**: Validate complete user flows

---

## 7. Design Decisions

### Decision 1: [Title]

**Context**: <!-- What problem does this solve? -->

**Decision**: <!-- What did we choose? -->

**Rationale**: <!-- Why this approach over alternatives? -->

**Trade-offs**:
- (+) Pro 1
- (+) Pro 2
- (-) Con 1
- (-) Con 2

**Alternatives Considered:**
1. Alternative 1 (rejected because...)
2. Alternative 2 (rejected because...)

---

### Decision 2: [Title]

**Context**:

**Decision**:

**Rationale**:

**Trade-offs**:

**Alternatives Considered:**

---

## 8. Context Invariants

> These rules MUST ALWAYS be true within this bounded context

1. **Invariant 1**: [Rule that cannot be violated]
   - Example: "Once finalized, conversation transcript MUST NOT change"

2. **Invariant 2**: [Rule that cannot be violated]
   - Example: "User MUST NOT access other users' data"

3. **Invariant 3**: [Rule that cannot be violated]

---

## 9. Dependencies

### System Dependencies

**This feature depends on:**
- Component/Service X (for capability Y)
- External API Z (version A.B.C+)

**This feature provides for:**
- Component/Service P (capability Q)

**Forbidden dependencies:**
❌ MUST NOT depend on [Context X] directly (reason: ...)

---

### Team Dependencies

- **Blocked by**: Team/Feature X (need contract Y)
- **Blocks**: Team/Feature Z (waiting for this contract)

---

## 10. Security & Compliance

### Security Checklist

- [ ] Authentication implemented (specify mechanism)
- [ ] Authorization checks for all endpoints
- [ ] Input validation (all user inputs sanitized)
- [ ] Output encoding (prevent XSS)
- [ ] Rate limiting configured
- [ ] Audit logging enabled
- [ ] PII handling compliant with privacy policy
- [ ] Secrets stored securely (not in code)
- [ ] HTTPS enforced
- [ ] CORS configured correctly

### Compliance Requirements

- [ ] GDPR: Right to deletion implemented
- [ ] GDPR: Data export functionality
- [ ] CCPA: Do-not-sell respected
- [ ] SOC2: Audit trail complete

### Data Classification

- [ ] Public data
- [ ] Internal data
- [ ] Confidential data (PII, credentials, etc.)

---

## 11. Migration Strategy (if modifying existing system)

### Backward Compatibility

- **Breaking changes?** Yes / No
- **If yes, migration path:** [Describe]

### Rollout Plan

1. Phase 1: Deploy feature flag (disabled)
2. Phase 2: Enable for internal users (1%)
3. Phase 3: Gradual rollout (10%, 50%, 100%)
4. Phase 4: Remove feature flag

### Rollback Plan

- **Rollback trigger:** [Condition that requires rollback]
- **Rollback steps:**
  1. Step 1
  2. Step 2

---

## 12. Monitoring & Observability

### Metrics to Track

- Metric 1: [Description, threshold]
- Metric 2: [Description, threshold]

### Alerts

- Alert 1: Error rate > 5% (page on-call)
- Alert 2: Latency > 2s (notify team channel)

### Logging

```json
{
  "timestamp": "ISO8601",
  "level": "INFO|WARN|ERROR",
  "context": "bounded_context.component",
  "message": "Human-readable message",
  "metadata": {
    "user_id": "...",
    "request_id": "..."
  }
}
```

---

## 13. Open Questions

- [ ] Question 1: [What needs to be resolved?]
- [ ] Question 2: [Waiting on decision from...]

---

## 14. References

- Related ADR: [Link]
- External documentation: [Link]
- Similar implementation: [Link]

---

**Document Status**: Draft | Under Review | Approved
**Reviewers**: [Names]
**Last Updated**: {date}
