# Design: Remove 1200 Minute Limit

> Part of [Remove 1200 Minute Monthly Limit](README.md)
> **SDD + TDD Enforcement**: Configuration + build change, no code modification required
>
> **⚠️ NOTE**: This spec provides a TEMPORARY workaround for self-hosted deployments. For a permanent solution that removes user accounts, subscriptions, and usage limits entirely, see **[Single-User Transformation](../../specs/001-single-user-transformation/)**.
>
> **Quick Comparison:**
> - **This spec (temporary)**: Set env var to bypass limit, keep all auth/subscription code
> - **Single-User Transformation (recommended)**: Remove auth, subscriptions, Firebase, Stripe entirely

---

## Quick Implementation Checklist

- [ ] **Step 1**: Create `app/.env` with `API_BASE_URL=http://YOUR_IP:8000/`
- [ ] **Step 2**: Build custom APK: `cd app && flutter build apk --release`
- [ ] **Step 3**: Edit backend YAML files: Set `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"`
- [ ] **Step 4**: Edit pusher YAML file: Set `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"`
- [ ] **Step 5**: Deploy backend with Helm/Docker
- [ ] **Step 6**: Verify backend env var: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH=0`
- [ ] **Step 7**: Install APK on Android device
- [ ] **Step 8**: Test app connects to your backend
- [ ] **Step 9**: Verify no "out of credits" banner
- [ ] **Step 10**: Test with Friend pendant + Local Whisper

**Key Point**: Cannot use Play Store app - must build custom APK.

---

## 1. Goals & Non-Goals

### Goals
- Remove the 1200 minute monthly transcription limit for self-hosted deployments
- Enable unlimited transcription when using custom STT providers
- Maintain compatibility with existing app and backend code
- Provide configuration-based solution (no code changes)

### Non-Goals

❌ **No code modifications**
- We will NOT modify Python backend code
- We will NOT modify Flutter app code
- We will NOT rebuild the mobile application

❌ **No multi-tenant impact**
- This change is for self-hosted single-user deployments only
- Cloud-hosted Omi service limits remain unchanged

❌ **No subscription bypass**
- We are not circumventing paid features
- This addresses a bug where custom STT users are incorrectly limited

---

## 2. Bounded Context Mapping

**Which bounded context(s) does this feature belong to?**

- [ ] Firmware (Device)
- [ ] Mobile Client (indirectly affected)
- [x] Backend Services (configuration change)
- [ ] AI/ML Pipeline

**Context boundaries:**

```mermaid
graph LR
    App[Mobile App] -->|API Requests| Backend[Backend Services]
    Backend -->|Returns Limits| App
    Config[Environment Config] -->|Sets Limits| Backend

    style Config fill:#90EE90
    style Backend fill:#FFD700
```

**Forbidden connections:**

```
App -.X.- Config (App cannot modify backend configuration)
```

---

## 3. Architecture

### System Components

```mermaid
graph TD
    A[Backend Helm Chart] -->|Environment Variables| B[Backend Container]
    B -->|Reads BASIC_TIER_MINUTES_LIMIT_PER_MONTH| C[subscription.py]
    C -->|Returns Limits| D[API Response]
    D -->|Subscription Data| E[Mobile App]
    E -->|Checks isOutOfCredits| F[UsageProvider]
    F -->|If limit > 0 AND used >= limit| G[OutOfCreditsWidget]

    style A fill:#90EE90
    style C fill:#FFD700
    style F fill:#87CEEB
```

### Data Flow

**Current Flow (With 1200 Minute Limit):**

```mermaid
sequenceDiagram
    participant App as Mobile App
    participant Backend as Backend API
    participant DB as Firestore

    App->>Backend: GET /v1/users/subscription
    Backend->>DB: get_user_valid_subscription(uid)
    DB-->>Backend: subscription data
    Backend->>Backend: get_plan_limits(plan=basic)
    Note over Backend: BASIC_TIER_MINUTES_LIMIT_PER_MONTH=1200<br/>Returns limit=72000 seconds
    Backend-->>App: {transcriptionSecondsLimit: 72000, transcriptionSecondsUsed: 75000}
    App->>App: isOutOfCredits check
    Note over App: 75000 >= 72000 → TRUE
    App->>App: Show "Upgrade to Unlimited" banner
```

**New Flow (After Configuration Change):**

```mermaid
sequenceDiagram
    participant App as Mobile App
    participant Backend as Backend API
    participant DB as Firestore

    App->>Backend: GET /v1/users/subscription
    Backend->>DB: get_user_valid_subscription(uid)
    DB-->>Backend: subscription data
    Backend->>Backend: get_plan_limits(plan=basic)
    Note over Backend: BASIC_TIER_MINUTES_LIMIT_PER_MONTH=0<br/>Returns limit=0 (unlimited)
    Backend-->>App: {transcriptionSecondsLimit: 0, transcriptionSecondsUsed: 75000}
    App->>App: isOutOfCredits check
    Note over App: limit=0, skip check → FALSE
    App->>App: Normal operation, no banner
```

---

## 4. Contract Definitions

> **CRITICAL**: No contract changes required - existing API contracts remain unchanged

### 4.1 API Contracts (unchanged)

**REST API:**

```yaml
# Existing endpoint (NO CHANGES)
paths:
  /v1/users/subscription:
    get:
      summary: Get user subscription and usage data
      responses:
        200:
          description: Success
          content:
            application/json:
              schema:
                type: object
                properties:
                  subscription:
                    $ref: '#/components/schemas/Subscription'
                  transcription_seconds_used:
                    type: integer
                  transcription_seconds_limit:
                    type: integer
                    # 0 means unlimited (existing behavior)
```

**Contract Rules:**

1. `transcription_seconds_limit=0` means unlimited (existing behavior, documented in code)
2. App MUST check `limit > 0` before enforcing restrictions (already implemented)
3. Backend MUST read limit from environment variable (already implemented)

---

### 4.2 Data Contracts

**Domain Models (unchanged):**

```python
# backend/utils/subscription.py
@dataclass
class PlanLimits:
    transcription_seconds: Optional[int]  # None or 0 = unlimited
    words_transcribed: Optional[int]
    insights_gained: Optional[int]
    memories_created: Optional[int]
```

**Invariants:**

- `transcription_seconds=None` or `=0` MUST be treated as unlimited
- Backend MUST respect `BASIC_TIER_MINUTES_LIMIT_PER_MONTH` environment variable
- App MUST check `transcriptionSecondsLimit > 0` before showing upgrade prompt

---

## 5. Domain Scenarios (Gherkin)

### Scenario 1: User with Custom STT - No Limit Enforcement

```gherkin
Given a user has configured Local Whisper as their STT provider
  And BASIC_TIER_MINUTES_LIMIT_PER_MONTH is set to "0"
  And the user has transcribed 2000 minutes this month
When the user opens the app home screen
Then the "Out of Credits" banner MUST NOT appear
  And the user CAN start new transcriptions
  And the app displays normal conversation list
```

**Forbidden:**
❌ App MUST NOT show upgrade prompts when limit is 0
❌ Backend MUST NOT block transcription when limit is 0

---

### Scenario 2: Subscription API Returns Unlimited Limit

```gherkin
Given BASIC_TIER_MINUTES_LIMIT_PER_MONTH is set to "0"
  And a basic tier user makes an API request to /v1/users/subscription
When the backend calculates plan limits
Then the response MUST include "transcription_seconds_limit": 0
  And the app's UsageProvider.isOutOfCredits MUST return false
  And no upgrade UI is displayed
```

**Forbidden:**
❌ Backend MUST NOT return a non-zero limit when env var is "0"
❌ App MUST NOT enforce limits when transcriptionSecondsLimit is 0

---

### Scenario 3: Friend Pendant Bluetooth Transcription

```gherkin
Given a Friend.com AI pendant is connected via Bluetooth
  And BASIC_TIER_MINUTES_LIMIT_PER_MONTH is set to "0"
  And the user has exceeded 1200 minutes historically
When the pendant streams audio to the app
Then transcription MUST proceed without interruption
  And no credit checks prevent processing
  And transcripts are saved normally
```

---

## 6. Technical Approach

### Technology Stack

| Layer | Technology | Version | Change Required |
|-------|-----------|---------|-----------------|
| Backend | Python FastAPI | 3.11+ | None (config only) |
| Deployment | Kubernetes/Helm | - | Environment variable update |
| Database | Firestore | - | None |
| Mobile App | Flutter/Dart | - | None |

### Configuration Files to Modify

1. **File**: `backend/charts/backend-listen/prod_omi_backend_listen_values.yaml`
   - **Line**: 260
   - **Current**: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "1200"`
   - **New**: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"`

2. **File**: `backend/charts/backend-listen/prod_omi_pusher_values.yaml`
   - **Line**: 264
   - **Current**: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "1200"`
   - **New**: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"`

### Testing Strategy

- **Integration Tests**: Verify backend returns `limit=0` when env var is `"0"`
- **Manual Testing**:
  1. Start backend with new configuration
  2. Use app to check subscription endpoint response
  3. Verify `isOutOfCredits` returns false
  4. Test transcription beyond 1200 minutes
  5. Confirm Friend pendant Bluetooth streaming works

---

## 7. Design Decisions

### Decision 1: Use Environment Variable Override

**Context**: Need to disable 1200 minute limit without modifying code

**Decision**: Set `BASIC_TIER_MINUTES_LIMIT_PER_MONTH="0"` in Helm chart values

**Rationale**:
- Codebase already supports `0` as unlimited (documented in code comments)
- No recompilation required for app or backend
- Survives software updates (config is versioned separately)
- Clean separation of configuration from code

**Trade-offs**:
- (+) Zero code changes
- (+) Works with existing app binaries
- (+) Reversible (just change config back)
- (+) Documented behavior in codebase
- (-) Requires backend redeploy (Helm upgrade)
- (-) Only works for self-hosted deployments

**Alternatives Considered:**
1. **Modify `has_transcription_credits()` function** (rejected - code modification required)
2. **Patch app to ignore limits** (rejected - requires building custom app)
3. **Run unlimited tier subscription** (rejected - requires Stripe integration for self-hosted)

---

### Decision 2: No Code Monkey Patching

**Context**: Could modify Python code to always return unlimited credits

**Decision**: Do NOT modify backend Python code - use configuration only

**Rationale**:
- Configuration changes are cleaner and more maintainable
- Code patches create technical debt
- Updates would overwrite manual code changes
- Environment variables are the intended extension point

**Trade-offs**:
- (+) Maintainable across updates
- (+) Follows infrastructure-as-code best practices
- (+) No risk of introducing bugs
- (-) Limited to what env vars support (acceptable for this use case)

---

## 8. Context Invariants

> These rules MUST ALWAYS be true within this bounded context

1. **Invariant 1**: When `BASIC_TIER_MINUTES_LIMIT_PER_MONTH="0"`, backend MUST treat basic plan as unlimited
   - Enforced by: `subscription.py:192` checks `limits.transcription_seconds > 0`

2. **Invariant 2**: App MUST NOT enforce limits when `transcriptionSecondsLimit=0`
   - Enforced by: `usage_provider.dart:55` checks `_subscription!.transcriptionSecondsLimit > 0`

3. **Invariant 3**: Configuration changes MUST NOT break existing API contracts
   - Enforced by: Only value changes, no schema modification

---

## 9. Dependencies

### System Dependencies

**This change depends on:**
- Kubernetes cluster running Omi backend
- Helm charts for deployment
- Access to modify Helm values files

**This change provides for:**
- Self-hosted users running Friend pendant with custom STT
- Local Whisper integration without artificial limits

**Forbidden dependencies:**
❌ MUST NOT depend on modified app binaries
❌ MUST NOT depend on database schema changes

---

## 10. Security & Compliance

### Security Checklist

- [x] Authentication implemented (existing Firestore auth)
- [x] Authorization checks for all endpoints (existing middleware)
- [x] No input validation changes (configuration only)
- [x] No new XSS vectors (no UI changes)
- [x] Rate limiting unchanged
- [x] Audit logging unchanged
- [x] No PII handling changes
- [x] Secrets storage unchanged (no new secrets)
- [x] HTTPS enforced (existing)
- [x] CORS configured correctly (existing)

### Self-Hosted Deployment Security

- **Single-user deployments**: This configuration is for personal use only
- **No multi-tenant impact**: Cloud Omi service uses different configuration
- **Data isolation**: User controls their own infrastructure

---

## 11. Migration Strategy

### Backward Compatibility

- **Breaking changes?** No
- **App compatibility**: Works with existing app binaries (no rebuild required)
- **Database migration**: None required

### Rollout Plan

1. **Phase 1**: Update Helm values files in version control
2. **Phase 2**: Apply Helm upgrade to Kubernetes cluster
3. **Phase 3**: Verify backend pods restart with new environment variables
4. **Phase 4**: Test subscription endpoint returns `limit=0`
5. **Phase 5**: Verify app behavior (no upgrade prompts)

### Rollback Plan

- **Rollback trigger**: If unexpected issues arise or users want limits back
- **Rollback steps:**
  1. Revert Helm values files to `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "1200"`
  2. Run `helm upgrade` to redeploy backend
  3. Verify limits are re-enabled

---

## 12. Monitoring & Observability

### Metrics to Track

- **Before**: Monitor `transcription_seconds_used` reaching 72000 (1200 min limit)
- **After**: Verify no artificial cap at 72000 seconds

### Alerts

- None required (configuration change only)
- Existing monitoring continues to track actual usage

### Logging

No logging changes required. Existing backend logs show:

```python
# backend/utils/subscription.py
def has_transcription_credits(uid: str) -> bool:
    # Logs remain unchanged
    # Returns True when limit=0 (unlimited)
```

---

## 13. Implementation Steps

### Step 1: Create App Environment Configuration

**File**: `app/.env` (create new file)

```bash
API_BASE_URL=http://YOUR_BACKEND_IP:8000/

# Examples:
# Local network: API_BASE_URL=http://192.168.1.100:8000/
# Cloud hosted: API_BASE_URL=https://your-domain.com/
# Localhost (emulator): API_BASE_URL=http://10.0.2.2:8000/

# Note: URL MUST end with trailing slash (/)
```

### Step 2: Build Custom Android APK

```bash
# Navigate to app directory
cd app

# Install Flutter dependencies
flutter pub get

# Build release APK
flutter build apk --release

# Output will be at:
# app/build/app/outputs/flutter-apk/app-release.apk
```

**Transfer APK to Android device**:
```bash
# Option 1: ADB (Android Debug Bridge)
adb install build/app/outputs/flutter-apk/app-release.apk

# Option 2: Manual transfer
# Copy app-release.apk to phone via USB/cloud and install manually
```

### Step 3: Update Backend Helm Chart Values

**File**: `backend/charts/backend-listen/prod_omi_backend_listen_values.yaml`

```yaml
# Line 260 - CHANGE THIS:
BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"  # Was "1200"
```

### Step 4: Update Pusher Helm Chart Values

**File**: `backend/charts/backend-listen/prod_omi_pusher_values.yaml`

```yaml
# Line 264 - CHANGE THIS:
BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "0"  # Was "1200"
```

### Step 5: Deploy Backend Configuration

```bash
# Navigate to backend directory
cd backend

# Apply Helm upgrade (adjust namespace/release name as needed)
helm upgrade omi-backend ./charts/backend-listen \
  --values ./charts/backend-listen/prod_omi_backend_listen_values.yaml \
  --namespace omi

# Verify pods restart
kubectl rollout status deployment/omi-backend -n omi
```

### Step 6: Verify Backend Configuration

```bash
# Check environment variable in running pod
kubectl exec -it deployment/omi-backend -n omi -- env | grep BASIC_TIER_MINUTES

# Should output:
# BASIC_TIER_MINUTES_LIMIT_PER_MONTH=0
```

### Step 7: Install Custom APK on Android Device

1. **Enable installation from unknown sources** on your Android device
2. **Transfer APK** to device (USB, email, cloud storage)
3. **Install app-release.apk**
4. **Launch the Omi app**

### Step 8: Test Backend Connection

```bash
# Optional: Check backend logs to verify app connections
kubectl logs -f deployment/omi-backend -n omi

# Look for API requests from your device
```

### Step 9: Test API Response (Optional)

```bash
# Call subscription endpoint (replace with your auth token and URL)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://your-backend-ip:8000/v1/users/subscription

# Response should include:
# "transcription_seconds_limit": 0
```

### Step 10: Test Mobile App Functionality

1. **Open custom Omi app** on Android device
2. **Sign in/authenticate** with your account
3. **Navigate to Settings → Usage**
4. **Verify** no "Out of Credits" banner appears
5. **Connect Friend pendant** via Bluetooth (Settings → Devices)
6. **Configure Local Whisper** (Settings → Developer → Speech-to-Text)
7. **Start new transcription**
8. **Verify transcription proceeds** without limit warnings
9. **Test beyond 1200 minutes** to confirm unlimited access

---

## 14. Open Questions

- [x] ✅ Does setting env var to "0" enable unlimited? **YES** (confirmed in code comments)
- [x] ✅ Will app handle `limit=0` correctly? **YES** (checks `> 0` before enforcing)
- [x] ✅ Are there other related limits to disable? **Optional** (words/insights/memories limits exist but aren't blocking)

---

## 15. References

- **Backend Subscription Logic**: [backend/utils/subscription.py](../../backend/utils/subscription.py)
- **App Usage Provider**: [app/lib/providers/usage_provider.dart](../../app/lib/providers/usage_provider.dart)
- **Helm Values**: [backend/charts/backend-listen/prod_omi_backend_listen_values.yaml](../../backend/charts/backend-listen/prod_omi_backend_listen_values.yaml)
- **Friend Pendant Support**: [app/lib/services/devices/friend_pendant_connection.dart](../../app/lib/services/devices/friend_pendant_connection.dart)

---

**Document Status**: Approved ✅
**Reviewers**: Self-hosted deployment users
**Last Updated**: 2026-01-01
