# Design: Single-User Transformation

> Part of [Single-User Transformation](README.md)
> **SDD + TDD Enforcement**: This spec MUST define contracts before implementation

---

## 1. Goals & Non-Goals

### Goals

- **Remove Firebase Dependency**: Eliminate Firebase Authentication and Firestore entirely
- **Remove Subscription System**: Delete all Stripe integration and payment processing code
- **Remove Usage Limits**: Eliminate transcription minutes, words, insights, and memories limits
- **Simplify Database**: Replace multi-tenant Firestore with single-user SQLite/PostgreSQL
- **Remove Authentication**: Eliminate user login, OAuth, and account management
- **Maintain Core Features**: Preserve all recording, transcription, memory, and chat functionality
- **Provide Migration Path**: Enable existing users to export/import their data
- **Simplify Deployment**: Make self-hosted deployment easier with fewer dependencies

### Non-Goals

❌ **No multi-user mode toggle**
- This is a one-way transformation to single-user only
- No runtime switching between multi-user and single-user modes
- No "admin" user concept

❌ **No cloud hosting support**
- Single-user architecture is for self-hosted deployments only
- SaaS hosting remains on the multi-user branch/fork

❌ **No backward API compatibility**
- Breaking change - new APIs will not accept user IDs or auth tokens
- Clients must be updated together with backend

❌ **No data access controls**
- All data accessible to the single user
- No row-level security, no ACLs

❌ **No cross-device sync with auth**
- Device sync may still work via local network pairing
- No Firebase cloud sync

---

## 2. Bounded Context Mapping

**Which bounded context(s) does this feature belong to?**

- [ ] Firmware (Device) - No changes
- [x] Mobile Client - Major changes to auth/subscription UI
- [x] Backend Services - Major architectural changes
- [ ] AI/ML Pipeline - No changes (already user-agnostic)

**Context boundaries:**

```mermaid
graph LR
    App[Mobile App] -->|REST API| Backend[Backend Services]
    Backend -->|SQL| DB[(SQLite/PostgreSQL)]
    Backend -->|File Storage| Storage[Local/S3 Storage]
    Backend -->|STT| AI[AI Pipeline]

    style App fill:#87CEEB
    style Backend fill:#FFD700
    style DB fill:#90EE90
```

**Forbidden connections:**

```
App -.X.- Database (App MUST use REST API, NOT direct DB access)
App -.X.- Firebase (Removed entirely)
Backend -.X.- Stripe (Removed entirely)
Backend -.X.- Multi-tenant user scoping (Single user only)
```

---

## 3. Architecture

### System Components

```mermaid
graph TD
    subgraph "Mobile App"
        AppUI[UI Layer]
        AppProviders[State Providers]
        AppAPI[API Client]
    end

    subgraph "Backend"
        API[REST API Router]
        Logic[Business Logic]
        Storage[Data Access Layer]
    end

    subgraph "Storage Layer"
        SQL[(SQLite/PostgreSQL)]
        Files[File Storage]
    end

    AppUI --> AppProviders
    AppProviders --> AppAPI
    AppAPI -->|HTTP| API
    API --> Logic
    Logic --> Storage
    Storage --> SQL
    Storage --> Files

    style AppUI fill:#87CEEB
    style API fill:#FFD700
    style SQL fill:#90EE90
```

### Data Flow

**Before (Multi-User with Auth):**

```mermaid
sequenceDiagram
    participant App
    participant Firebase Auth
    participant Backend
    participant Firestore

    App->>Firebase Auth: Login with Google/Apple
    Firebase Auth-->>App: ID Token
    App->>Backend: API Request + ID Token
    Backend->>Firebase Auth: Verify Token
    Firebase Auth-->>Backend: User UID
    Backend->>Firestore: Query users/{uid}/data
    Firestore-->>Backend: User Data
    Backend-->>App: Response
```

**After (Single-User, No Auth):**

```mermaid
sequenceDiagram
    participant App
    participant Backend
    participant Database

    App->>Backend: API Request (no auth)
    Backend->>Database: Query data (no user filter)
    Database-->>Backend: Data
    Backend-->>App: Response
```

---

## 4. Contract Definitions

### 4.1 API Contracts

**REST API Changes:**

#### Before (Multi-User):
```yaml
paths:
  /v1/conversations:
    get:
      security:
        - BearerAuth: []  # Firebase ID Token required
      parameters:
        - name: Authorization
          in: header
          required: true
          schema:
            type: string
      responses:
        200:
          description: User's conversations
        401:
          description: Unauthorized
```

#### After (Single-User):
```yaml
paths:
  /v1/conversations:
    get:
      security: []  # No authentication
      responses:
        200:
          description: All conversations (single user)
```

**Contract Rules:**

1. **No Authentication Required**: All endpoints accessible without tokens
2. **No User ID Parameters**: Endpoints no longer accept or require `uid` parameter
3. **Backward Incompatible**: Clients sending auth tokens will have them ignored
4. **Simplified Responses**: Remove subscription/usage limit fields from responses

---

### 4.2 Database Contracts

**Firestore (Before):**
```typescript
// Multi-tenant structure
users/{uid}/
  conversations/{conversation_id}
  memories/{memory_id}
  people/{person_id}
  chat_sessions/{session_id}
  hourly_usage/{timestamp}
```

**SQL Database (After):**
```sql
-- Single-user flat tables
CREATE TABLE conversations (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    transcript_segments JSONB,
    processing_status TEXT,
    -- No user_id column
);

CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    structured_data JSONB,
    category TEXT,
    -- No user_id column
);

CREATE TABLE people (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    speaker_embedding BLOB,
    -- No user_id column
);

CREATE TABLE chat_sessions (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    -- No user_id column
);

CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    session_id TEXT REFERENCES chat_sessions(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value JSONB NOT NULL
);
```

**Invariants:**

- All tables single-tenant (no user_id foreign keys)
- Settings stored in key-value table
- No access control columns (created_by, owned_by, etc.)

---

### 4.3 Configuration Contracts

**Environment Variables to Remove:**

```bash
# Firebase (DELETE ALL)
SERVICE_ACCOUNT_JSON
FIREBASE_API_KEY

# Authentication (DELETE ALL)
GOOGLE_CLIENT_ID
GOOGLE_CLIENT_SECRET
APPLE_CLIENT_ID
APPLE_TEAM_ID
APPLE_KEY_ID
APPLE_PRIVATE_KEY

# Payments (DELETE ALL)
STRIPE_API_KEY
STRIPE_WEBHOOK_SECRET
STRIPE_CONNECT_WEBHOOK_SECRET
STRIPE_UNLIMITED_MONTHLY_PRICE_ID
STRIPE_UNLIMITED_ANNUAL_PRICE_ID

# Subscription (DELETE ALL)
SUBSCRIPTION_LAUNCH_DATE
BASIC_TIER_MINUTES_LIMIT_PER_MONTH
BASIC_TIER_WORDS_TRANSCRIBED_LIMIT_PER_MONTH
BASIC_TIER_INSIGHTS_GAINED_LIMIT_PER_MONTH
BASIC_TIER_MEMORIES_CREATED_LIMIT_PER_MONTH
MARKETPLACE_APP_REVIEWERS

# Admin (DELETE)
ADMIN_KEY
```

**New Environment Variables:**

```bash
# Database
DATABASE_TYPE=sqlite  # or postgresql
DATABASE_PATH=/data/omi.db  # for SQLite
DATABASE_URL=postgresql://...  # for PostgreSQL

# Storage
STORAGE_TYPE=local  # or s3
STORAGE_PATH=/data/recordings

# Optional: S3 storage
S3_BUCKET=
S3_ACCESS_KEY=
S3_SECRET_KEY=
```

---

### 4.4 Error Contract

**Standard Error Format (Unchanged):**

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {}
  }
}
```

**Removed Error Codes:**

| Code (Removed) | Reason |
|----------------|--------|
| `UNAUTHORIZED` | No authentication |
| `INVALID_TOKEN` | No tokens |
| `SUBSCRIPTION_REQUIRED` | No subscriptions |
| `OUT_OF_CREDITS` | No usage limits |
| `PAYMENT_REQUIRED` | No payments |

---

## 5. Domain Scenarios (Gherkin)

### Scenario 1: First Launch - No Authentication

```gherkin
Given the user has installed the Omi app for the first time
  And the backend is running in single-user mode
When the user launches the app
Then the app MUST skip authentication screens
  And the app MUST connect directly to the configured backend
  And the app MUST load the main conversation screen
  And the user CAN start recording immediately
```

**Forbidden:**
❌ App MUST NOT show login screen
❌ App MUST NOT require Firebase configuration
❌ App MUST NOT request user credentials

---

### Scenario 2: Unlimited Transcription

```gherkin
Given the user has recorded 5000 minutes of audio
  And the backend is running in single-user mode
When the user starts a new recording
Then the backend MUST process the recording without limit checks
  And no usage tracking MUST occur
  And no "out of credits" error CAN occur
```

**Forbidden:**
❌ Backend MUST NOT check monthly usage limits
❌ Backend MUST NOT track hourly usage metrics
❌ App MUST NOT display subscription upgrade prompts

---

### Scenario 3: Data Migration from Multi-User

```gherkin
Given a user has data in the multi-user Firestore deployment
  And the user wants to migrate to single-user mode
When the user runs the export tool
Then the tool MUST download all conversations from Firestore users/{uid}/conversations
  And the tool MUST download all memories from users/{uid}/memories
  And the tool MUST download all people from users/{uid}/people
  And the tool MUST download all chat sessions from users/{uid}/chat_sessions
  And the tool MUST export to a JSON file
When the user runs the import tool on the single-user backend
Then the tool MUST insert all data into the SQLite/PostgreSQL database
  And the data MUST be accessible via the new API
  And no user_id fields MUST exist in the imported data
```

---

### Scenario 4: Settings Persistence

```gherkin
Given the user has configured their language preference as "English"
  And they have set transcription vocabulary words
When the user restarts the app
Then the settings MUST persist in the local database
  And no Firebase sync MUST occur
```

---

### Scenario 5: API Call Without Authentication

```gherkin
Given the backend is running in single-user mode
When the app makes a request to GET /v1/memories
  And the request does NOT include an Authorization header
Then the backend MUST return all memories
  And the backend MUST NOT return a 401 Unauthorized error
```

**Forbidden:**
❌ Backend MUST NOT require Authorization header
❌ Backend MUST NOT validate Firebase tokens
❌ Backend MUST NOT reject unauthenticated requests

---

## 6. Technical Approach

### Technology Stack

| Layer | Technology | Version | Change |
|-------|-----------|---------|--------|
| Backend Database | SQLite | 3.40+ | **New** (replacing Firestore) |
| Backend Database (Alternative) | PostgreSQL | 15+ | **New** (option for larger deployments) |
| Backend ORM | SQLAlchemy | 2.0+ | **New** (for SQL abstraction) |
| Backend Auth Middleware | FastAPI Depends | - | **Removed** |
| Firebase Admin SDK | - | - | **Removed** |
| Stripe SDK | - | - | **Removed** |
| Mobile Auth | Firebase Auth | - | **Removed** |
| Mobile State | Provider | 6.0+ | Simplified (no auth state) |

### Design Patterns

- **Repository Pattern**: Abstract database access behind repositories for easier testing
- **Single-Instance Pattern**: Backend assumes single user, no multi-tenancy logic
- **Configuration-Based Storage**: Support both SQLite (embedded) and PostgreSQL (networked)

### Testing Strategy

- **Unit Tests**: Test business logic without database (mock repositories)
- **Integration Tests**: Test database operations with test SQLite instance
- **Migration Tests**: Verify Firestore export → SQL import correctness
- **E2E Tests**: Test app → backend → database full flow

---

## 7. Design Decisions

### Decision 1: SQLite as Default Database

**Context**: Need to replace Firestore with a relational database for single-user deployments.

**Decision**: Use SQLite as the default database, with PostgreSQL as an optional alternative.

**Rationale**:
- SQLite is embedded (no separate database server required)
- Zero configuration for typical single-user deployments
- Excellent performance for single-user workloads
- Easy backup (single file)
- PostgreSQL option available for users wanting network access or larger scale

**Trade-offs**:
- (+) Simple deployment (single file database)
- (+) No database server to manage
- (+) Fast for single-user workloads
- (+) Easy to backup/restore
- (-) No concurrent write access from multiple processes (acceptable for single-user)
- (-) File-based, so not ideal for network storage

**Alternatives Considered:**
1. **PostgreSQL only** (rejected: overkill for typical single-user deployment)
2. **JSON file storage** (rejected: no ACID guarantees, poor query performance)
3. **Keep Firestore in offline mode** (rejected: still requires Firebase SDK, complex queries)

---

### Decision 2: Remove Authentication Entirely (No Optional Mode)

**Context**: Could implement optional authentication or keep auth but make it optional.

**Decision**: Remove all authentication code entirely from single-user version.

**Rationale**:
- Simplifies codebase significantly (~30% code reduction)
- No ambiguity about security model
- Forces proper deployment practices (firewall, VPN, etc.)
- No risk of misconfigured auth leaving system vulnerable
- Clear separation from multi-user version

**Trade-offs**:
- (+) Simpler codebase
- (+) Fewer dependencies
- (+) No auth-related bugs
- (+) Clear security model
- (-) Users must secure deployment with external tools (firewall, VPN)
- (-) Not suitable for network-exposed deployments without additional security

**Alternatives Considered:**
1. **Optional authentication** (rejected: complexity, testing burden, security risks)
2. **Basic HTTP auth** (rejected: adds back authentication complexity)
3. **API key** (rejected: still auth, just simpler)

---

### Decision 3: Provide Migration Tool (Not Automated)

**Context**: Existing users have data in Firestore that they want to keep.

**Decision**: Provide separate export and import tools that users run manually.

**Rationale**:
- One-time migration, not worth building automated flow
- Users can inspect exported data before importing
- Allows users to clean up data during migration
- Simpler than in-app migration wizard

**Trade-offs**:
- (+) Simple implementation
- (+) User control over process
- (+) Easy to debug if issues occur
- (-) Requires manual steps
- (-) Not seamless for users

**Alternatives Considered:**
1. **In-app migration wizard** (rejected: complex, rare use case)
2. **Automatic background migration** (rejected: risky, opaque)
3. **No migration tool** (rejected: loses existing user data)

---

### Decision 4: Keep API Structure Similar (Not Identical)

**Context**: Could redesign APIs entirely or keep them similar to multi-user version.

**Decision**: Keep API paths and structure similar, but remove authentication and user-scoping.

**Rationale**:
- Easier to maintain shared AI pipeline code
- Easier for users familiar with multi-user version
- Reduces testing burden
- Simpler to document differences

**Trade-offs**:
- (+) Familiar to existing users
- (+) Less code divergence
- (+) Easier to port features from multi-user version
- (-) Some endpoints may have awkward naming without user context

**Alternatives Considered:**
1. **Complete API redesign** (rejected: unnecessary complexity)
2. **Keep APIs 100% identical** (rejected: impossible without user IDs)

---

## 8. Context Invariants

> These rules MUST ALWAYS be true within this bounded context

1. **Invariant 1**: The system MUST assume exactly one user exists
   - No user_id columns in database
   - No user authentication or authorization
   - All data belongs to the single user

2. **Invariant 2**: No usage limits MUST ever be enforced
   - No transcription minute limits
   - No word count limits
   - No insights or memory limits
   - No subscription checks

3. **Invariant 3**: Backend MUST NOT require any Firebase services
   - No Firebase Authentication
   - No Firestore database
   - No Firebase Cloud Messaging for push (local notifications only)

4. **Invariant 4**: Backend MUST NOT integrate with payment processors
   - No Stripe integration
   - No subscription management
   - No payment webhooks

5. **Invariant 5**: Data MUST be accessible without authentication
   - API endpoints do not require tokens
   - Deployment security is user's responsibility (firewall, VPN, etc.)

---

## 9. Dependencies

### System Dependencies

**This feature depends on:**
- SQLite 3.40+ (embedded) OR PostgreSQL 15+ (networked)
- SQLAlchemy 2.0+ (Python ORM)
- Local file storage OR S3-compatible storage

**This feature provides for:**
- Simplified self-hosted deployments
- Migration from multi-user to single-user

**Removed dependencies:**
- Firebase Admin SDK
- Firebase Authentication
- Firestore client libraries
- Stripe SDK (Python)
- Google OAuth libraries
- Apple Sign-In libraries

---

### Team Dependencies

- **Not blocked**: This is a self-contained transformation
- **Does not block**: Multi-user version continues separately (fork)

---

## 10. Security & Compliance

### Security Checklist

- [ ] ~~Authentication implemented~~ **REMOVED** (single-user, no auth)
- [ ] ~~Authorization checks for all endpoints~~ **REMOVED**
- [x] Input validation (all user inputs sanitized) - **UNCHANGED**
- [x] Output encoding (prevent XSS) - **UNCHANGED**
- [ ] ~~Rate limiting configured~~ **OPTIONAL** (single user, less critical)
- [x] Audit logging enabled - **SIMPLIFIED** (local logs only)
- [x] PII handling - **SIMPLIFIED** (single user owns all data)
- [x] Secrets stored securely (STT API keys, etc.) - **UNCHANGED**
- [x] HTTPS enforced - **RECOMMENDED** (deployment dependent)
- [ ] ~~CORS configured correctly~~ **SIMPLIFIED** (single-origin deployment)

### Deployment Security

**User Responsibility:**
Users deploying single-user Omi MUST secure their deployment using:
- **Firewall**: Block external access to backend port
- **VPN**: Access backend only via VPN
- **Local network**: Deploy on non-routable network
- **Reverse proxy with auth**: If exposing to internet, use nginx/Caddy with HTTP auth

**Application does NOT provide:**
- Network-level security
- Access control lists
- User authentication

### Compliance Requirements

- [ ] ~~GDPR: Multi-user data separation~~ **N/A** (single user)
- [x] GDPR: Right to deletion (user can delete database file)
- [x] GDPR: Data export (user owns database file, can export SQL)
- [ ] ~~Multi-tenant data isolation~~ **N/A** (single user)

---

## 11. Migration Strategy

### Backward Compatibility

- **Breaking changes?** **YES** - This is a complete architecture change
- **Migration path:**
  1. Export data from multi-user Firestore deployment
  2. Install single-user version
  3. Import data into single-user database
  4. Reconfigure app to connect to new backend

### Rollout Plan

This is not a gradual rollout - it's a separate deployment model:

1. **Phase 1**: Develop single-user backend with SQLite
2. **Phase 2**: Develop migration export tool (Firestore → JSON)
3. **Phase 3**: Develop migration import tool (JSON → SQLite/PostgreSQL)
4. **Phase 4**: Update mobile app to support no-auth mode
5. **Phase 5**: Document deployment and migration process
6. **Phase 6**: Release single-user version as separate branch/release

### Rollback Plan

- **Rollback trigger**: User wants to return to multi-user deployment
- **Rollback steps:**
  1. Export data from single-user database to JSON
  2. Deploy multi-user backend
  3. Import data into Firestore under a user account
  4. Reconfigure app with Firebase credentials

---

## 12. Monitoring & Observability

### Metrics to Track

- **Recording count**: Total recordings stored
- **Storage usage**: Disk space consumed by recordings and database
- **Transcription processing time**: How long STT takes
- **Database size**: Growth over time

### Alerts

- **Storage space low**: < 10% disk space remaining
- **Database errors**: Any SQLite/PostgreSQL errors
- **STT service unavailable**: External STT provider down

### Logging

```json
{
  "timestamp": "2026-01-01T15:00:00Z",
  "level": "INFO",
  "context": "backend.api",
  "message": "Conversation created",
  "metadata": {
    "conversation_id": "uuid",
    "duration_seconds": 120
  }
}
```

**Simplified from multi-user:**
- No `user_id` in logs
- No `request_id` for multi-tenant tracing
- Local file logging (no cloud logging service)

---

## 13. Implementation Plan

### Phase 1: Backend Database Layer (Week 1-2)

**Tasks:**
1. Set up SQLAlchemy models for all entities
2. Create repository interfaces
3. Implement SQLite repository
4. Implement PostgreSQL repository (optional)
5. Write unit tests for repositories

**Files to Create:**
- `backend/database/models.py` - SQLAlchemy models
- `backend/database/repositories/` - Repository implementations
- `backend/database/migrations/` - Database schema migrations

**Files to Delete:**
- `backend/database/auth.py` - Firebase auth utilities
- `backend/routers/auth.py` - OAuth endpoints
- `backend/routers/payment.py` - Stripe endpoints
- `backend/utils/subscription.py` - Subscription logic

---

### Phase 2: Backend API Layer (Week 3-4)

**Tasks:**
1. Remove authentication middleware from all endpoints
2. Update all routers to use new repositories
3. Remove subscription/usage limit checks
4. Remove payment endpoints
5. Write integration tests for APIs

**Files to Modify:**
- `backend/routers/conversations.py` - Remove `uid` parameter
- `backend/routers/memories.py` - Remove `uid` parameter
- `backend/routers/chat.py` - Remove `uid` parameter
- `backend/routers/people.py` - Remove `uid` parameter
- `backend/main.py` - Remove auth middleware

**Files to Delete:**
- `backend/utils/other/endpoints.py` (auth middleware)

---

### Phase 3: Migration Tools (Week 5)

**Tasks:**
1. Build Firestore export tool
2. Build SQL import tool
3. Write migration tests
4. Document migration process

**Files to Create:**
- `backend/tools/export_firestore.py` - Export from Firestore to JSON
- `backend/tools/import_sql.py` - Import from JSON to SQLite/PostgreSQL
- `backend/tools/README.md` - Migration documentation

---

### Phase 4: Mobile App Updates (Week 6-7)

**Tasks:**
1. Remove Firebase Auth SDK
2. Remove authentication screens
3. Remove subscription UI
4. Update providers to remove user state
5. Add backend URL configuration
6. Write app tests

**Files to Modify:**
- `app/lib/services/auth_service.dart` - **DELETE**
- `app/lib/providers/auth_provider.dart` - **DELETE**
- `app/lib/providers/usage_provider.dart` - **DELETE**
- `app/lib/pages/auth/` - **DELETE** (all auth screens)
- `app/lib/pages/settings/subscription_page.dart` - **DELETE**
- `app/lib/main.dart` - Remove auth initialization
- `app/pubspec.yaml` - Remove firebase_auth, google_sign_in, sign_in_with_apple

**Files to Create:**
- `app/lib/config/backend_config.dart` - Backend URL configuration

---

### Phase 5: Testing & Documentation (Week 8)

**Tasks:**
1. End-to-end testing
2. Performance testing
3. Write deployment documentation
4. Write migration guide
5. Update README files

---

## 14. Open Questions

- [x] **Database choice**: SQLite or PostgreSQL? **Answer: SQLite default, PostgreSQL optional**
- [x] **Migration automation**: Manual or automated? **Answer: Manual tools (export/import)**
- [x] **API compatibility**: Keep similar or redesign? **Answer: Keep similar, remove auth**
- [ ] **File storage**: Local filesystem or S3? **Answer: TBD based on deployment needs**
- [ ] **Backup strategy**: How should users backup data? **Answer: Document SQLite file backup + recording folder backup**

---

## 15. References

- **Firestore Data Export**: [Firebase Admin SDK Documentation](https://firebase.google.com/docs/firestore/manage-data/export-import)
- **SQLAlchemy Documentation**: [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/)
- **FastAPI Dependency Injection**: [FastAPI Depends](https://fastapi.tiangolo.com/tutorial/dependencies/)

---

**Document Status**: Draft
**Reviewers**: TBD
**Last Updated**: 2026-01-01
