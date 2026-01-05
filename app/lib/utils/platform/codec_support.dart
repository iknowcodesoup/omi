import 'dart:io';
import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter/foundation.dart';

/// Minimum Android API level required for native LC3 codec support
const int kMinAndroidApiForLc3 = 33; // Android 13

/// Cached result of LC3 support check to avoid repeated device info queries
bool? _cachedLc3Support;
int? _cachedApiLevel;

/// Checks if the current device supports native LC3 audio codec.
///
/// LC3 codec requires Android 13+ (API level 33) for MediaCodec support.
/// On iOS and other platforms, this always returns false.
///
/// Results are cached after the first call to avoid repeated device info queries.
///
/// [deviceInfo] Optional DeviceInfoPlugin for testing. If null, uses default instance.
Future<bool> supportsNativeLc3([DeviceInfoPlugin? deviceInfo]) async {
  // Return cached result if available
  if (_cachedLc3Support != null) {
    return _cachedLc3Support!;
  }

  // Check if platform is Android
  if (!Platform.isAndroid) {
    _cachedLc3Support = false;
    return false;
  }

  try {
    final plugin = deviceInfo ?? DeviceInfoPlugin();
    final androidInfo = await plugin.androidInfo;
    final sdkInt = androidInfo.version.sdkInt;

    // Cache the result
    _cachedLc3Support = sdkInt >= kMinAndroidApiForLc3;
    _cachedApiLevel = sdkInt;

    debugPrint('[CodecSupport] Android API level: $sdkInt, LC3 supported: $_cachedLc3Support');
    return _cachedLc3Support!;
  } catch (e) {
    // If we can't determine Android version, assume unsupported
    debugPrint('[CodecSupport] Error checking LC3 support: $e');
    _cachedLc3Support = false;
    return false;
  }
}

/// Gets the Android API level of the current device.
///
/// Returns null on non-Android platforms or if the API level cannot be determined.
///
/// [deviceInfo] Optional DeviceInfoPlugin for testing. If null, uses default instance.
Future<int?> getAndroidApiLevel([DeviceInfoPlugin? deviceInfo]) async {
  // Return cached result if available
  if (_cachedApiLevel != null) {
    return _cachedApiLevel;
  }

  if (!Platform.isAndroid) {
    return null;
  }

  try {
    final plugin = deviceInfo ?? DeviceInfoPlugin();
    final androidInfo = await plugin.androidInfo;
    _cachedApiLevel = androidInfo.version.sdkInt;
    return _cachedApiLevel;
  } catch (e) {
    debugPrint('[CodecSupport] Error getting Android API level: $e');
    return null;
  }
}

/// Gets a user-friendly error message for unsupported platforms.
///
/// [apiLevel] The Android API level, or null for non-Android platforms.
String getUnsupportedPlatformMessage({int? apiLevel}) {
  if (apiLevel == null) {
    // Non-Android platform (iOS, etc.)
    return 'Offline mode requires Android 13 or later. '
        'This feature is not available on your current platform.';
  } else {
    // Android device with API level < 33
    final androidVersion = _getAndroidVersionName(apiLevel);
    return 'Offline mode requires Android 13 or later. '
        'Your device is running Android $androidVersion (API $apiLevel). '
        'Please upgrade your device or use online mode.';
  }
}

/// Converts Android API level to user-friendly version name.
String _getAndroidVersionName(int apiLevel) {
  switch (apiLevel) {
    case 21:
      return '5.0 (Lollipop)';
    case 22:
      return '5.1 (Lollipop)';
    case 23:
      return '6.0 (Marshmallow)';
    case 24:
      return '7.0 (Nougat)';
    case 25:
      return '7.1 (Nougat)';
    case 26:
      return '8.0 (Oreo)';
    case 27:
      return '8.1 (Oreo)';
    case 28:
      return '9 (Pie)';
    case 29:
      return '10';
    case 30:
      return '11';
    case 31:
      return '12';
    case 32:
      return '12L';
    case 33:
      return '13';
    case 34:
      return '14';
    default:
      return apiLevel >= 33 ? '13+' : 'Unknown';
  }
}

/// Clears the cached LC3 support check result.
///
/// This is primarily used for testing to reset state between tests.
@visibleForTesting
void clearCodecSupportCache() {
  _cachedLc3Support = null;
  _cachedApiLevel = null;
}
