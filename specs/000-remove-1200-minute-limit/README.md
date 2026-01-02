---
status: complete
priority: low
created: '2026-01-01'
created_at: '2026-01-01T21:48:02.615Z'
updated_at: '2026-01-01T21:48:02.615Z'
completed_at: '2026-01-01T21:48:02.615Z'
completed: '2026-01-01'
transitions:
  - status: complete
    at: '2026-01-01T21:48:02.615Z'
---
# Spec: Remove 1200 Minute Monthly Limit

> **Status**: ✅ Complete (Temporary Workaround)
> **Created**: 2026-01-01
> **Owner**: Self-hosted deployment users
>
> **⚠️ NOTE**: This is a TEMPORARY workaround. For a permanent solution, see **[Single-User Transformation](../001-single-user-transformation/)**

## Quick Summary

**What's needed**:
1. ✅ Modify 2 backend YAML files (set limit to `"0"`)
2. ✅ Create `app/.env` with your backend URL
3. ✅ Build custom Android APK with Flutter
4. ✅ Deploy backend + install custom APK

**Cannot use Play Store app** - must build custom APK to connect to self-hosted backend.

---

## Problem Statement

The Omi application enforces a 1200 minute monthly transcription limit for basic tier users, even when using custom Speech-to-Text (STT) providers. This is problematic for self-hosted deployments where:

1. Users bring their own STT service (Local Whisper or Custom STT)
2. No cloud costs are incurred by the Omi backend
3. The app claims "freely use Omi if you bring your own STT" but still enforces the limit
4. The upgrade prompt appears on the main transcription page after the limit is reached

For self-hosted Friend.com AI pendant users running their own LLM and STT infrastructure, this artificial limit blocks functionality unnecessarily.

## Current Behavior

### Backend Configuration
- **Environment Variable**: `BASIC_TIER_MINUTES_LIMIT_PER_MONTH=1200`
- **Location**: `backend/charts/backend-listen/prod_omi_backend_listen_values.yaml:260`
- **Also in**: `backend/charts/backend-listen/prod_omi_pusher_values.yaml:264`

### Enforcement Logic

**Backend** ([backend/utils/subscription.py:22-23](../../backend/utils/subscription.py#L22-L23)):
```python
BASIC_TIER_MINUTES_LIMIT_PER_MONTH = int(os.getenv('BASIC_TIER_MINUTES_LIMIT_PER_MONTH', '0'))
BASIC_TIER_MONTHLY_SECONDS_LIMIT = BASIC_TIER_MINUTES_LIMIT_PER_MONTH * 60
```

**Check Function** ([backend/utils/subscription.py:180-196](../../backend/utils/subscription.py#L180-L196)):
```python
def has_transcription_credits(uid: str) -> bool:
    subscription = users_db.get_user_valid_subscription(uid)
    if not subscription:
        return False

    usage = get_monthly_usage_for_subscription(uid)
    limits = get_plan_limits(subscription.plan)

    # Check transcription seconds (0 means unlimited)
    if limits.transcription_seconds and limits.transcription_seconds > 0:
        if usage.get('transcription_seconds', 0) >= limits.transcription_seconds:
            return False  # ❌ BLOCKS USER HERE

    return True
```

**App Logic** ([app/lib/providers/usage_provider.dart:50-60](../../app/lib/providers/usage_provider.dart#L50-L60)):
```dart
bool get isOutOfCredits {
  if (_forceOutOfCredits) return true;
  if (_subscription == null) return false;
  if (_subscription!.subscription.plan == PlanType.unlimited) return false;
  // For basic plan, check if used is >= limit and limit is not 0 (unlimited).
  if (_subscription!.transcriptionSecondsLimit > 0 &&
      _subscription!.transcriptionSecondsUsed >= _subscription!.transcriptionSecondsLimit) {
    return true;  // ❌ TRIGGERS UPGRADE UI
  }
  return false;
}
```

**UI Display** ([app/lib/pages/home/widgets/out_of_credits_widget.dart:14-18](../../app/lib/pages/home/widgets/out_of_credits_widget.dart#L14-L18)):
```dart
Consumer<UsageProvider>(
  builder: (context, usageProvider, child) {
    if (!usageProvider.isOutOfCredits) {
      return const SizedBox.shrink();
    }
    // Shows "Monthly limit reached - Check Usage" banner
```

## Proposed Solution

For self-hosted deployments, **completely disable the 1200 minute limit** and **configure the app to connect to your backend**.

### Changes Required

#### 1. Backend Configuration - Set limit to unlimited

**File**: `backend/charts/backend-listen/prod_omi_backend_listen_values.yaml`
- **Line 260**: Change `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "1200"` to `"0"`

**File**: `backend/charts/backend-listen/prod_omi_pusher_values.yaml`
- **Line 264**: Change `BASIC_TIER_MINUTES_LIMIT_PER_MONTH: "1200"` to `"0"`

#### 2. Build Custom Android App - Point to your backend

**Create**: `app/.env`
```bash
API_BASE_URL=http://YOUR_BACKEND_IP:8000/
# Example: API_BASE_URL=http://192.168.1.100:8000/
```

**Build APK**:
```bash
cd app
flutter pub get
flutter build apk --release
```

**Output**: `app/build/app/outputs/flutter-apk/app-release.apk`

#### 3. Deploy Backend

Deploy your backend with the modified configuration (Docker, Kubernetes, or direct Python).

#### 4. Install Custom APK

Transfer `app-release.apk` to your Android device and install.

### Why This Works

The existing codebase already handles `0` as "unlimited":

**From** [backend/utils/subscription.py:192-194](../../backend/utils/subscription.py#L192-L194):
```python
# Check transcription seconds (0 means unlimited)
if limits.transcription_seconds and limits.transcription_seconds > 0:
    if usage.get('transcription_seconds', 0) >= limits.transcription_seconds:
```

**From** [app/lib/providers/usage_provider.dart:55-56](../../app/lib/providers/usage_provider.dart#L55-L56):
```dart
// For basic plan, check if used is >= limit and limit is not 0 (unlimited).
if (_subscription!.transcriptionSecondsLimit > 0 &&
```

Both backend and frontend already check `> 0` before enforcing limits, so setting the value to `0` effectively disables enforcement.

## Implementation

See [DESIGN.md](DESIGN.md) for detailed implementation plan.

## Prerequisites

- **Flutter SDK**: Install from https://flutter.dev/docs/get-started/install
- **Android SDK**: Required for building APK
- **Backend Infrastructure**: Docker/Kubernetes or Python environment
- **Friend.com Pendant**: For Bluetooth testing

## Testing

1. ✅ Create `app/.env` with your backend URL
2. ✅ Build custom APK: `flutter build apk --release`
3. ✅ Install APK on Android device
4. ✅ Set `BASIC_TIER_MINUTES_LIMIT_PER_MONTH=0` in backend config
5. ✅ Deploy/restart backend services
6. ✅ Verify app connects to your backend (check logs)
7. ✅ Verify app no longer shows "out of credits" banner
8. ✅ Confirm transcription works beyond 1200 minutes
9. ✅ Test with Friend pendant Bluetooth connection
10. ✅ Verify Local Whisper STT integration functions properly

## Alternative Approaches Considered

### Option 1: Modify App Logic (❌ Rejected)
- **Why**: Requires building custom app from source
- **Complexity**: High (Flutter build, signing, distribution)
- **Maintenance**: Must rebuild on every app update

### Option 2: Bypass Backend Check (❌ Rejected)
- **Why**: Modifying Python backend code
- **Complexity**: Medium
- **Issue**: Still sends limit data to app

### Option 3: Environment Variable + Custom APK (✅ Selected)
- **Why**: Clean, configuration-based backend solution + custom app build
- **Complexity**: Medium (backend config + Flutter build)
- **Maintenance**: Backend config survives updates; app needs rebuild on updates
- **Compatibility**: Works with existing codebase architecture

## Impact Analysis

### What Changes
- Backend environment configuration files (YAML)
- App build configuration (`.env` file)
- **Requires building custom APK** (cannot use Play Store app)

### What Doesn't Change
- App source code (no Dart modifications)
- Backend Python code (config only)
- Backend API contracts unchanged
- Bluetooth communication unaffected
- STT provider selection still works

### Self-Hosted Use Case
For users running:
- Friend.com AI pendant (Bluetooth)
- Local Whisper STT
- Custom LLM backend

This change enables **unlimited transcription** without modifying application code.

## References

- **Friend Pendant BLE**: [app/lib/services/devices/friend_pendant_connection.dart](../../app/lib/services/devices/friend_pendant_connection.dart)
- **Backend Subscription Logic**: [backend/utils/subscription.py](../../backend/utils/subscription.py)
- **App Usage Provider**: [app/lib/providers/usage_provider.dart](../../app/lib/providers/usage_provider.dart)
- **Transcription Router**: [backend/routers/transcribe.py:80](../../backend/routers/transcribe.py#L80)

---

**Next Steps**: Review [DESIGN.md](DESIGN.md) for implementation details
